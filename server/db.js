'use strict';

const mysql = require('mysql2/promise');
const config = require('./config');

// 连接池（v1 是单连接 createConnection，并发一高就排队）
const pool = mysql.createPool(config.db);

/** 业务错误：携带 HTTP 状态码，错误中间件据此响应 */
class AppError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/**
 * 事务助手：拿到连接 → 开事务 → 执行 → 提交/回滚 → 归还连接。
 * 回滚后包装错误信息，避免直接把 MySQL 错误抛给上层。
 */
async function withTransaction(work) {
  const conn = await pool.getConnection();
  try {
    await conn.beginTransaction();
    const result = await work(conn);
    await conn.commit();
    return result;
  } catch (err) {
    try { await conn.rollback(); } catch (_) { /* 回滚失败只能记录 */ }
    if (err instanceof AppError) throw err;
    // 常见的约束冲突给出友好提示
    if (err && err.code === 'ER_NO_REFERENCED_ROW_2') {
      throw new AppError(400, '订单包含无效的菜品引用');
    }
    throw err;
  } finally {
    conn.release();
  }
}

/** 连接可用性检查，server.js 启动时调用 */
async function checkConnection() {
  const conn = await pool.getConnection();
  await conn.ping();
  conn.release();
}

module.exports = { pool, AppError, withTransaction, checkConnection };
