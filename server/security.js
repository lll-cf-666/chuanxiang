'use strict';

const crypto = require('crypto');
const jwt = require('jsonwebtoken');
const config = require('./config');
const { AppError } = require('./db');

// ================= 密码：scrypt + 随机盐 + 恒定时间比较 =================
const SCRYPT_PARAMS = { N: 16384, r: 8, p: 1 };
const KEY_LEN = 64;

function hashPassword(plain) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(plain, salt, KEY_LEN, SCRYPT_PARAMS).toString('hex');
  return `scrypt$${salt}$${hash}`;
}

function verifyPassword(plain, stored) {
  if (typeof stored !== 'string') return false;
  const parts = stored.split('$');
  if (parts.length !== 3 || parts[0] !== 'scrypt') return false;
  const [, salt, expectedHex] = parts;
  const actual = crypto.scryptSync(plain, salt, KEY_LEN, SCRYPT_PARAMS);
  const expected = Buffer.from(expectedHex, 'hex');
  if (actual.length !== expected.length) return false;
  return crypto.timingSafeEqual(actual, expected);
}

// ================= JWT =================
function signToken(payload) {
  return jwt.sign(payload, config.jwt.secret, { expiresIn: config.jwt.expiresIn });
}

function verifyToken(token) {
  return jwt.verify(token, config.jwt.secret);
}

// ================= 鉴权中间件 =================
function authenticateToken(req, res, next) {
  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1];
  if (!token) return res.status(401).json({ error: '未登录' });
  try {
    req.user = verifyToken(token);
    next();
  } catch (err) {
    return res.status(403).json({ error: 'Token 无效或已过期' });
  }
}

function requireMerchant(req, res, next) {
  if (req.user.role !== 'merchant') {
    return next(new AppError(403, '无权限，只有商家才能操作'));
  }
  next();
}

// ================= 登录限流（内存版，单进程够用） =================
// 说明：多实例部署需换 Redis 等共享存储。
const attempts = new Map(); // ip -> { count, resetAt }

function loginRateLimit(req, res, next) {
  const ip = req.ip || req.socket.remoteAddress || 'unknown';
  const now = Date.now();
  const record = attempts.get(ip);

  if (record && now > record.resetAt) {
    attempts.delete(ip);
  }

  const current = attempts.get(ip);
  if (current && current.count >= config.limits.loginMaxAttempts) {
    const waitSec = Math.ceil((current.resetAt - now) / 1000);
    return res.status(429).json({
      error: `尝试次数过多，请 ${Math.ceil(waitSec / 60)} 分钟后再试`
    });
  }
  next();
}

function recordLoginFailure(ip) {
  const now = Date.now();
  const key = ip || 'unknown';
  const record = attempts.get(key);
  if (!record || now > record.resetAt) {
    attempts.set(key, { count: 1, resetAt: now + config.limits.loginWindowMs });
  } else {
    record.count += 1;
  }
}

function clearLoginFailures(ip) {
  attempts.delete(ip || 'unknown');
}

// 轻量防内存泄漏：定期清理过期记录
setInterval(() => {
  const now = Date.now();
  for (const [key, record] of attempts) {
    if (now > record.resetAt) attempts.delete(key);
  }
}, 60 * 1000).unref();

module.exports = {
  hashPassword,
  verifyPassword,
  signToken,
  verifyToken,
  authenticateToken,
  requireMerchant,
  loginRateLimit,
  recordLoginFailure,
  clearLoginFailures
};
