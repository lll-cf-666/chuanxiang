'use strict';

const express = require('express');
const { pool, AppError } = require('../db');
const { authenticateToken } = require('../security');
const pickup = require('../pickup');

const router = express.Router();

// ================= 菜品列表（含真实库存，前端据此置灰售罄） =================
// ?q= 关键词搜索：LIKE 模糊匹配名称/描述，参数化占位防注入；q 为空返回全量
router.get('/dishes', async (req, res, next) => {
  try {
    const q = typeof req.query.q === 'string' ? req.query.q.trim().slice(0, 50) : '';
    const kw = `%${q}%`;
    const [dishes] = q
      ? await pool.execute(
          'SELECT id, name, price, stock, img_url, specs FROM dishes WHERE name LIKE ? OR specs LIKE ? ORDER BY id ASC',
          [kw, kw]
        )
      : await pool.execute(
          'SELECT id, name, price, stock, img_url, specs FROM dishes ORDER BY id ASC'
        );
    res.json(dishes);
  } catch (err) {
    next(err);
  }
});

// ================= 热销推荐位：按历史总销量排 Top4 =================
// LEFT JOIN 保证零销量的菜也参与排行（INNER JOIN 会把新菜整行丢掉）
// 答辩点：聚合统计 + 排行；线上可加时间窗（WHERE o.create_time > 近7天）
router.get('/recommend', async (req, res, next) => {
  try {
    const [rows] = await pool.execute(
      `SELECT d.id, d.name, d.price, d.stock, d.img_url, d.specs,
              COALESCE(SUM(oi.count), 0) AS sales
         FROM dishes d
         LEFT JOIN order_items oi ON oi.dish_id = d.id
        GROUP BY d.id, d.name, d.price, d.stock, d.img_url, d.specs
        ORDER BY sales DESC, d.id ASC
        LIMIT 4`
    );
    res.json(rows);
  } catch (err) {
    next(err);
  }
});

// ================= 单个菜品（供前端对账时逐条获取） =================
router.get('/dishes/:id', async (req, res, next) => {
  try {
    const id = Number.parseInt(req.params.id, 10);
    if (!Number.isInteger(id) || id <= 0) throw new AppError(400, '无效的菜品 ID');
    const [rows] = await pool.execute(
      'SELECT id, name, price, stock, img_url, specs FROM dishes WHERE id = ? LIMIT 1',
      [id]
    );
    if (rows.length === 0) throw new AppError(404, '菜品不存在');
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});

// ================= 我的订单（顾客可查看自己下过的单，含明细） =================
router.get('/my/orders', authenticateToken, async (req, res, next) => {
  try {
    const [orders] = await pool.execute(
      `SELECT o.id, o.total_price, o.status, o.create_time,
              r.rating, r.comment AS review_comment
         FROM orders o
         LEFT JOIN reviews r ON r.order_id = o.id
        WHERE o.user_id = ?
        ORDER BY o.create_time DESC
        LIMIT 50`,
      [req.user.id]
    );

    let items = [];
    if (orders.length > 0) {
      const orderIds = orders.map(o => o.id);
      const [rows] = await pool.query(
        `SELECT oi.order_id, oi.spec, oi.count, d.name AS dish_name, d.price
           FROM order_items oi
           LEFT JOIN dishes d ON oi.dish_id = d.id
          WHERE oi.order_id IN (?)`,
        [orderIds]
      );
      items = rows;
    }

    const list = orders.map(order => {
      const mine = items.filter(i => i.order_id === order.id);
      return {
        ...order,
        pickupNo: pickup(order.id),
        item_count: mine.reduce((sum, i) => sum + (Number(i.count) || 0), 0),
        items: mine.map(i => ({
          name: i.dish_name || '已下架菜品',
          spec: i.spec || '默认',
          count: i.count,
          price: i.price
        }))
      };
    });

    res.json({ orders: list });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
