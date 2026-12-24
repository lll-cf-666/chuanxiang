'use strict';

const express = require('express');
const { pool, AppError } = require('../db');
const { authenticateToken } = require('../security');
const wsHub = require('../ws');
const pickup = require('../pickup');

const router = express.Router();

// ================= 订单评价：已完成订单可评 1~5 星 + 一句话评语 =================
// 约束三重校验：订单存在且属于本人、状态必须已完成、一单一评（UNIQUE 兜底）
router.post('/review', authenticateToken, async (req, res, next) => {
  try {
    const orderId = Number.parseInt(req.body && req.body.orderId, 10);
    const rating = Number.parseInt(req.body && req.body.rating, 10);
    const comment = typeof (req.body && req.body.comment) === 'string'
      ? req.body.comment.trim().slice(0, 200) : '';

    if (!Number.isInteger(orderId) || orderId <= 0) {
      throw new AppError(400, '无效的订单 ID');
    }
    if (!Number.isInteger(rating) || rating < 1 || rating > 5) {
      throw new AppError(400, '评分必须是 1~5 星');
    }

    const [orders] = await pool.execute(
      'SELECT id, user_id, status FROM orders WHERE id = ? LIMIT 1',
      [orderId]
    );
    if (orders.length === 0) throw new AppError(404, '订单不存在');
    const order = orders[0];
    if (order.user_id !== req.user.id) throw new AppError(403, '只能评价自己的订单');
    if (order.status !== '已完成') throw new AppError(409, '订单完成后才能评价');

    try {
      await pool.execute(
        'INSERT INTO reviews (order_id, user_id, rating, comment) VALUES (?, ?, ?, ?)',
        [orderId, req.user.id, rating, comment]
      );
    } catch (err) {
      if (err && err.code === 'ER_DUP_ENTRY') {
        throw new AppError(409, '这个订单已经评价过了');
      }
      throw err;
    }

    // 广播给商户端：实时好评提醒（答辩点：评价闭环）
    wsHub.broadcast('new_review', { orderId, pickupNo: pickup(orderId), rating, comment });

    res.json({ code: 200, message: '评价成功，感谢反馈' });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
