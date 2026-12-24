'use strict';

const express = require('express');
const { pool, AppError } = require('../db');
const {
  hashPassword,
  verifyPassword,
  signToken,
  loginRateLimit,
  recordLoginFailure,
  clearLoginFailures
} = require('../security');

const router = express.Router();

// ================= 登录 =================
router.post('/login', loginRateLimit, async (req, res, next) => {
  const ip = req.ip || req.socket.remoteAddress;
  try {
    const { username, password } = req.body || {};
    if (typeof username !== 'string' || typeof password !== 'string' || !username.trim() || !password) {
      return res.status(400).json({ error: '请输入账号和密码' });
    }

    const [rows] = await pool.execute(
      'SELECT id, username, password_hash, role, nickname FROM users WHERE username = ? LIMIT 1',
      [username.trim()]
    );

    if (rows.length === 0 || !verifyPassword(password, rows[0].password_hash)) {
      recordLoginFailure(ip);
      return res.status(401).json({ error: '账号或密码错误' });
    }

    clearLoginFailures(ip);
    const user = rows[0];
    const token = signToken({ id: user.id, username: user.username, role: user.role, nickname: user.nickname });
    res.json({ code: 200, token, role: user.role, nickname: user.nickname });
  } catch (err) {
    next(err);
  }
});

// ================= 首次启动播种演示账号 =================
// 密码只在进程内存里出现，落库是 scrypt 哈希；重复启动幂等。
async function seedDemoAccounts() {
  const demoUsers = [
    { username: 'admin', password: '123456', role: 'merchant', nickname: '川香小馆老板' },
    { username: 'customer', password: '123456', role: 'customer', nickname: '顾客小川' }
  ];
  for (const u of demoUsers) {
    const [rows] = await pool.execute('SELECT id FROM users WHERE username = ? LIMIT 1', [u.username]);
    if (rows.length === 0) {
      await pool.execute(
        'INSERT INTO users (username, password_hash, role, nickname) VALUES (?, ?, ?, ?)',
        [u.username, hashPassword(u.password), u.role, u.nickname]
      );
      console.log(`  🌱 已创建演示账号：${u.username} / ${u.password}（${u.role}）`);
    }
  }
}

module.exports = { router, seedDemoAccounts };
