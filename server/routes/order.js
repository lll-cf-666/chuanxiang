'use strict';

const express = require('express');
const { pool, AppError, withTransaction } = require('../db');
const { authenticateToken } = require('../security');
const wsHub = require('../ws');
const pickupNo = require('../pickup');

const router = express.Router();

const MIN_COUNT = 1;
const MAX_COUNT = 99;
const MAX_ITEMS = 50;
const MAX_ORDER_PRICE = 100000; // 单笔上限，防止异常大额订单

/** 清洗并校验下单条目：数量必须为正整数（v1 负数可反向加库存） */
function sanitizeItems(rawItems) {
  if (!Array.isArray(rawItems) || rawItems.length === 0) {
    throw new AppError(400, '订单不能为空');
  }
  if (rawItems.length > MAX_ITEMS) {
    throw new AppError(400, `单笔订单最多 ${MAX_ITEMS} 个条目`);
  }

  const cleaned = [];
  const merged = new Map(); // 相同 dish+spec 合并，避免竞态下重复行

  for (const raw of rawItems) {
    const dishId = Number.parseInt(raw && raw.dish_id, 10);
    const count = Number.parseInt(raw && raw.count, 10);
    const spec = typeof (raw && raw.spec) === 'string' ? raw.spec.slice(0, 50) : '默认';

    if (!Number.isInteger(dishId) || dishId <= 0) {
      throw new AppError(400, '订单包含无效的菜品 ID');
    }
    if (!Number.isInteger(count) || count < MIN_COUNT || count > MAX_COUNT) {
      throw new AppError(400, '购买数量必须为 1-99 之间的整数');
    }

    const key = `${dishId}::${spec}`;
    if (merged.has(key)) {
      merged.get(key).count += count;
      if (merged.get(key).count > MAX_COUNT) {
        throw new AppError(400, '同一菜品的购买数量超出限制');
      }
    } else {
      const item = { dishId, spec, count };
      merged.set(key, item);
      cleaned.push(item);
    }
  }
  return cleaned;
}

// ================= 提交订单 =================
// v2 核心修复：
//  1) 总价由后端按数据库价格重算（v1 信任前端传入，可 1 分钱买单）
//  2) 事务包裹：插订单、插明细、扣库存原子完成
//  3) SELECT ... FOR UPDATE 锁行 + 库存不足校验 + 条件更新（stock >= count，永不扣成负数）
router.post('/order', authenticateToken, async (req, res, next) => {
  try {
    const items = sanitizeItems(req.body && req.body.items);

    const result = await withTransaction(async (conn) => {
      // 1. 逐项锁行、校验、按库存截断数量
      let totalPrice = 0;
      const settled = [];

      for (const item of items) {
        const [rows] = await conn.execute(
          'SELECT id, name, price, stock FROM dishes WHERE id = ? FOR UPDATE',
          [item.dishId]
        );
        if (rows.length === 0) {
          throw new AppError(400, `菜品不存在（ID=${item.dishId}），下单已取消`);
        }
        const dish = rows[0];
        if (!Number.isInteger(dish.stock) || dish.stock < item.count) {
          throw new AppError(409, `「${dish.name}」库存不足（剩余 ${dish.stock} 份），下单已取消`);
        }

        const [update] = await conn.execute(
          'UPDATE dishes SET stock = stock - ? WHERE id = ? AND stock >= ?',
          [item.count, dish.id, item.count]
        );
        if (update.affectedRows !== 1) {
          throw new AppError(409, `「${dish.name}」库存校验失败，下单已取消`);
        }

        totalPrice += Number(dish.price) * item.count;
        settled.push({ ...item, dishName: dish.name, price: dish.price });
      }

      totalPrice = Math.round(totalPrice * 100) / 100;
      if (totalPrice <= 0 || totalPrice > MAX_ORDER_PRICE) {
        throw new AppError(400, '订单金额异常，已拒绝');
      }

      // 2. 写订单主表（总价是后端算的，不是前端传的）
      // v3 支付闭环：下单先进「待支付」，顾客调 /pay 确认后才变「待接单」并推给商户
      const [orderResult] = await conn.execute(
        "INSERT INTO orders (user_id, total_price, status, pay_status) VALUES (?, ?, '待支付', 'unpaid')",
        [req.user.id, totalPrice]
      );
      const orderId = orderResult.insertId;

      // 3. 写明细
      const values = [settled.map(s => [orderId, s.dishId, s.spec, s.count])];
      await conn.query(
        'INSERT INTO order_items (order_id, dish_id, spec, count) VALUES ?',
        values
      );

      return { orderId, totalPrice, settled };
    });

    res.json({
      code: 200,
      message: '订单已提交，请完成支付',
      orderId: result.orderId,
      pickupNo: pickupNo(result.orderId),
      totalPrice: result.totalPrice,
      payStatus: 'unpaid',
      items: result.settled.map(s => ({ name: s.dishName, spec: s.spec, count: s.count, price: s.price }))
    });
    // 注意：此处不广播 new_order——支付成功（/pay 路由）后才推给商户端
  } catch (err) {
    next(err);
  }
});

// ================= 模拟支付 =================
// 状态机：待支付 + unpaid → 待接单 + paid（同一事务原子翻转）
// 幂等/并发防护：FOR UPDATE 锁单 + WHERE pay_status='unpaid' 条件更新，重复支付 409
// 线上替换点：mock 交易号换成微信支付 prepay_id/transaction_id + 支付回调验签
router.post('/pay', authenticateToken, async (req, res, next) => {
  try {
    const orderId = Number.parseInt(req.body && req.body.orderId, 10);
    if (!Number.isInteger(orderId) || orderId <= 0) {
      throw new AppError(400, '无效的订单 ID');
    }

    const paid = await withTransaction(async (conn) => {
      const [rows] = await conn.execute(
        'SELECT id, user_id, total_price, pay_status, status FROM orders WHERE id = ? FOR UPDATE',
        [orderId]
      );
      if (rows.length === 0) throw new AppError(404, '订单不存在');
      const order = rows[0];
      if (order.user_id !== req.user.id) throw new AppError(403, '只能支付自己的订单');
      if (order.pay_status === 'paid') {
        throw new AppError(409, `订单已支付${order.status !== '待接单' ? `（当前状态：${order.status}）` : ''}，请勿重复支付`);
      }
      if (order.status !== '待支付') {
        throw new AppError(409, `订单状态为「${order.status}」，支付失败了`);
      }

      // 模拟第三方支付网关出单：交易号 = PAY + 时间戳 + 订单号
      const txnNo = `PAY${Date.now()}${String(orderId).padStart(6, '0')}`;
      const [update] = await conn.execute(
        "UPDATE orders SET pay_status = 'paid', status = '待接单', pay_txn_no = ? WHERE id = ? AND pay_status = 'unpaid' AND status = '待支付'",
        [txnNo, orderId]
      );
      if (update.affectedRows !== 1) {
        throw new AppError(409, '订单状态刚被更新，支付失败了');
      }

      // 广播 new_order 需要明细，事务内一并查出
      const [items] = await conn.query(
        `SELECT oi.spec, oi.count, d.name AS dishName, d.price
           FROM order_items oi
           LEFT JOIN dishes d ON oi.dish_id = d.id
          WHERE oi.order_id = ?`,
        [orderId]
      );
      return { txnNo, totalPrice: Number(order.total_price), items };
    });

    // 支付成功这一刻，订单才对商户端可见
    wsHub.broadcast('new_order', {
      orderId,
      pickupNo: pickupNo(orderId),
      totalPrice: paid.totalPrice,
      customer: req.user.nickname || '顾客',
      items: paid.items.map(s => ({ name: s.dishName || '已下架菜品', spec: s.spec || '默认', count: s.count, price: s.price }))
    });

    res.json({
      code: 200,
      message: '支付成功，商家已接单准备中',
      orderId,
      payStatus: 'paid',
      payTxnNo: paid.txnNo,
      totalPrice: paid.totalPrice
    });
  } catch (err) {
    next(err);
  }
});

// ================= 顾客取消订单 =================
// 状态机：「待支付」「待接单」可取消（商户已接单后要走线下沟通）
// 事务保证：状态翻转 + 库存回滚原子完成；条件更新防并发（商户同时接单时只有一方成功）
// 待支付取消 = 未付款直接关闭；待接单取消 = 已付款，线上会触发原路退款
router.post('/cancel', authenticateToken, async (req, res, next) => {
  try {
    const orderId = Number.parseInt(req.body && req.body.orderId, 10);
    if (!Number.isInteger(orderId) || orderId <= 0) {
      throw new AppError(400, '无效的订单 ID');
    }

    await withTransaction(async (conn) => {
      const [rows] = await conn.execute(
        'SELECT id, user_id, status, pay_status FROM orders WHERE id = ? FOR UPDATE',
        [orderId]
      );
      if (rows.length === 0) throw new AppError(404, '订单不存在');
      if (rows[0].user_id !== req.user.id) throw new AppError(403, '只能取消自己的订单');
      if (rows[0].status !== '待接单' && rows[0].status !== '待支付') {
        throw new AppError(409, `订单当前状态为「${rows[0].status}」，商户已在处理，取消失败了`);
      }

      const [update] = await conn.execute(
        "UPDATE orders SET status = '已取消' WHERE id = ? AND status IN ('待接单', '待支付')",
        [orderId]
      );
      if (update.affectedRows !== 1) {
        throw new AppError(409, '订单状态刚被商户更新，取消失败了');
      }

      // 库存回滚：明细数量全部加回菜品
      const [items] = await conn.execute(
        'SELECT dish_id, count FROM order_items WHERE order_id = ?',
        [orderId]
      );
      for (const it of items) {
        await conn.execute(
          'UPDATE dishes SET stock = stock + ? WHERE id = ?',
          [it.count, it.dish_id]
        );
      }
      return { items, wasPaid: rows[0].pay_status === 'paid' };
    }).then(({ items, wasPaid }) => {
      // 广播给商户端：订单从列表消失/变灰
      wsHub.broadcast('order_update', { orderId, status: '已取消' });
      res.json({
        code: 200,
        message: wasPaid
          ? '订单已取消，库存已返还，支付金额将原路退回（模拟）'
          : '订单已取消，未支付订单已关闭，库存已返还',
        orderId,
        refunded: items.map(i => ({ dishId: i.dish_id, count: i.count }))
      });
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
