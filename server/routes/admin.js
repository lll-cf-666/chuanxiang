'use strict';

const express = require('express');
const { pool, AppError, withTransaction } = require('../db');
const { authenticateToken, requireMerchant } = require('../security');
const wsHub = require('../ws');
const pickup = require('../pickup');

const router = express.Router();

// 商家接口：登录 + 商家角色双重校验
router.use(authenticateToken, requireMerchant);

// ================= 订单列表（分页） =================
router.get('/orders', async (req, res, next) => {
  try {
    const page = Math.max(1, Number.parseInt(req.query.page, 10) || 1);
    const pageSize = Math.min(50, Math.max(1, Number.parseInt(req.query.pageSize, 10) || 20));
    const offset = (page - 1) * pageSize;

    const [orders] = await pool.execute(
      `SELECT o.id, o.total_price, o.status, o.create_time, u.nickname AS customer_name
         FROM orders o
         LEFT JOIN users u ON o.user_id = u.id
        WHERE o.status != '待支付'   -- 待支付订单顾客尚未付款，商户不可见不可接
        ORDER BY o.create_time DESC
        LIMIT ? OFFSET ?`,
      [pageSize, offset]
    );

    let items = [];
    if (orders.length > 0) {
      const orderIds = orders.map(o => o.id);
      // IN (?) 的批量占位由 mysql2 展开为 (?,?,...)
      const [rows] = await pool.query(
        `SELECT oi.*, d.name AS dish_name, d.price AS price
           FROM order_items oi
           LEFT JOIN dishes d ON oi.dish_id = d.id
          WHERE oi.order_id IN (?)`,
        [orderIds]
      );
      items = rows;
    }

    const list = orders.map(order => ({
      ...order,
      pickupNo: pickup(order.id),
      items: items.filter(i => i.order_id === order.id)
    }));

    res.json({ orders: list, page, pageSize });
  } catch (err) {
    next(err);
  }
});

// ================= 订单状态机 =================
// 待接单 → 已接单 → 已完成，单向流转。
// 用「条件 UPDATE + affectedRows」保证并发下也只有一个请求能改成功，
// 状态冲突返回 409（v1 可以把已完成的单再改成已接单来回刷）。
const TRANSITIONS = {
  '待接单': { action: 'accept', next: '已接单', okFrom: '待接单' },
  '已接单': { action: 'complete', next: '已完成', okFrom: '已接单' }
};

router.post('/order/:action', async (req, res, next) => {
  try {
    const action = req.params.action;
    const orderId = Number.parseInt(req.body && req.body.orderId, 10);
    if (!Number.isInteger(orderId) || orderId <= 0) {
      throw new AppError(400, '无效的订单 ID');
    }

    const actionLabel = action === 'accept' ? '接单' : '完成订单';
    const rule = Object.values(TRANSITIONS).find(t => t.action === action);
    if (!rule) {
      throw new AppError(400, '未知的订单操作');
    }

    const changed = await withTransaction(async (conn) => {
      const [rows] = await conn.execute(
        'SELECT id, status FROM orders WHERE id = ? FOR UPDATE',
        [orderId]
      );
      if (rows.length === 0) throw new AppError(404, '订单不存在');

      const current = rows[0].status;
      if (current !== rule.okFrom) {
        throw new AppError(409, `订单当前状态为「${current}」，不能执行「${actionLabel}」`);
      }

      const [update] = await conn.execute(
        'UPDATE orders SET status = ? WHERE id = ? AND status = ?',
        [rule.next, orderId, rule.okFrom]
      );
      return update.affectedRows === 1;
    });

    if (!changed) {
      throw new AppError(409, '订单状态已被其他操作修改，请刷新后重试');
    }

    res.json({ code: 200, message: action === 'accept' ? '接单成功' : '订单已完成', status: rule.next });

    // 状态变更广播：多商户窗口同步、顾客小程序将来收「接单提醒」用
    wsHub.broadcast('order_update', { orderId, status: rule.next });

  } catch (err) {
    next(err);
  }
});

// ================= 库存管理：补货 / 减货 / 直接设定 =================
// delta 模式：在当前库存上加减（今天补货 +50、卖剩要下架 -1）
// set 模式：直接把库存设为指定值（盘库后一键校准）
// 下限 0：GREATEST(0, ...) 保证减货永远减不成负数
const STOCK_MAX = 9999;

router.post('/dish/:id/stock', async (req, res, next) => {
  try {
    const dishId = Number.parseInt(req.params.id, 10);
    if (!Number.isInteger(dishId) || dishId <= 0) {
      throw new AppError(400, '无效的菜品 ID');
    }

    const body = req.body || {};
    const hasDelta = body.delta !== undefined;
    const hasSet = body.set !== undefined;
    if (hasDelta === hasSet) {
      throw new AppError(400, '参数二选一：delta（加减）或 set（直接设定）');
    }

    let sql; let params;
    if (hasDelta) {
      const delta = Number.parseInt(body.delta, 10);
      if (!Number.isInteger(delta) || delta === 0 || Math.abs(delta) > 1000) {
        throw new AppError(400, 'delta 必须是 ±1~1000 的非零整数');
      }
      sql = 'UPDATE dishes SET stock = GREATEST(0, stock + ?) WHERE id = ?';
      params = [delta, dishId];
    } else {
      const set = Number.parseInt(body.set, 10);
      if (!Number.isInteger(set) || set < 0 || set > STOCK_MAX) {
        throw new AppError(400, `set 必须是 0~${STOCK_MAX} 的整数`);
      }
      sql = 'UPDATE dishes SET stock = ? WHERE id = ?';
      params = [set, dishId];
    }

    const [update] = await pool.execute(sql, params);
    if (update.affectedRows !== 1) {
      throw new AppError(404, '菜品不存在');
    }

    const [rows] = await pool.execute('SELECT id, name, stock FROM dishes WHERE id = ?', [dishId]);
    const dish = rows[0];

    // 广播库存变化：商户页多窗口同步；顾客端刷新菜单即见新库存
    wsHub.broadcast('stock_update', { dishId: dish.id, name: dish.name, stock: dish.stock });

    res.json({ code: 200, message: `「${dish.name}」库存已更新为 ${dish.stock}`, dishId: dish.id, stock: dish.stock });
  } catch (err) {
    next(err);
  }
});

// ================= 经营统计：今日单量/营收 + 评分口碑 + 近7日营收趋势 =================
router.get('/stats', async (req, res, next) => {
  try {
    const [rows] = await pool.execute(
      `SELECT
         (SELECT COUNT(*) FROM orders
           WHERE DATE(create_time) = CURDATE()
             AND status IN ('待接单', '已接单', '已完成')) AS today_orders,
         (SELECT COALESCE(SUM(total_price), 0) FROM orders
           WHERE status = '已完成' AND DATE(create_time) = CURDATE()) AS today_revenue,
         (SELECT COALESCE(AVG(rating), 0) FROM reviews) AS avg_rating,
         (SELECT COUNT(*) FROM reviews) AS review_count,
         (SELECT COUNT(*) FROM reviews WHERE rating >= 4) AS good_count`
    );
    const s = rows[0];

    // 近 7 天已完成营收：按日期分组，补零到 7 天（条形图数据）
    const [trend] = await pool.execute(
      `SELECT DATE_FORMAT(d.day, '%m-%d') AS day_label,
              COALESCE(SUM(o.total_price), 0) AS revenue
         FROM (SELECT CURDATE() - INTERVAL n DAY AS day
                 FROM (SELECT 0 n UNION SELECT 1 UNION SELECT 2 UNION SELECT 3
                       UNION SELECT 4 UNION SELECT 5 UNION SELECT 6) nums) d
         LEFT JOIN orders o
           ON DATE(o.create_time) = d.day AND o.status = '已完成'
        GROUP BY d.day ORDER BY d.day ASC`
    );
    const trend7 = trend.map(r => ({
      day: r.day_label,
      revenue: Math.round(Number(r.revenue) * 100) / 100
    }));

    res.json({
      todayOrders: Number(s.today_orders),
      todayRevenue: Number(s.today_revenue),
      avgRating: Math.round(Number(s.avg_rating) * 10) / 10,
      reviewCount: Number(s.review_count),
      goodRate: Number(s.review_count) > 0
        ? Math.round(Number(s.good_count) / Number(s.review_count) * 100) : 0,
      trend7
    });
  } catch (err) {
    next(err);
  }
});

// ================= 新增菜品：菜单维护闭环（商户自助加菜，无需动数据库） =================
router.post('/dish', async (req, res, next) => {
  try {
    const body = req.body || {};
    const name = typeof body.name === 'string' ? body.name.trim().slice(0, 50) : '';
    const price = Number(body.price);
    const stock = Number.parseInt(body.stock === undefined ? 30 : body.stock, 10);
    const imgUrl = typeof body.img_url === 'string' ? body.img_url.trim().slice(0, 200) : '';
    const specs = typeof body.specs === 'string' ? body.specs.trim().slice(0, 100) : '';

    if (!name) throw new AppError(400, '菜品名称不能为空');
    if (!Number.isFinite(price) || price <= 0 || price > 9999) {
      throw new AppError(400, '价格必须是 0.01~9999 的数字');
    }
    if (!Number.isInteger(stock) || stock < 0 || stock > STOCK_MAX) {
      throw new AppError(400, `库存必须是 0~${STOCK_MAX} 的整数`);
    }

    const rounded = Math.round(price * 100) / 100;
    const [result] = await pool.execute(
      'INSERT INTO dishes (name, price, stock, img_url, specs) VALUES (?, ?, ?, ?, ?)',
      [name, rounded, stock, imgUrl || null, specs || null]
    );

    const [rows] = await pool.execute(
      'SELECT id, name, price, stock, img_url, specs FROM dishes WHERE id = ?',
      [result.insertId]
    );
    const dish = rows[0];

    // 广播：商户页多窗口同步 + 顾客端菜单即时多出新菜
    wsHub.broadcast('menu_update', { action: 'create', dish });

    res.json({ code: 200, message: `「${dish.name}」已上架（¥${dish.price}，库存 ${dish.stock}）`, dish });
  } catch (err) {
    next(err);
  }
});

// ================= 取餐叫号：广播 next_call，商户大屏/前台弹横幅 =================
router.post('/call-number', async (req, res, next) => {
  try {
    const orderId = Number.parseInt(req.body && req.body.orderId, 10);
    if (!Number.isInteger(orderId) || orderId <= 0) {
      throw new AppError(400, '无效的订单 ID');
    }
    const [rows] = await pool.execute('SELECT id, status FROM orders WHERE id = ?', [orderId]);
    if (rows.length === 0) throw new AppError(404, '订单不存在');
    if (rows[0].status !== '已接单') {
      throw new AppError(409, '只有「已接单」的订单才能叫号取餐');
    }
    const no = pickup(orderId);
    wsHub.broadcast('next_call', { orderId, pickupNo: no });
    res.json({ code: 200, message: `叫号成功：请 ${no} 取餐`, pickupNo: no });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
