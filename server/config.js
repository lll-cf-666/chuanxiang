'use strict';

const path = require('path');
const fs = require('fs');

// 优先读取项目根目录的 .env（不在 server 目录，方便统一管理）
const ENV_PATH = path.join(__dirname, '..', '.env');

if (!process.env.SKIP_DOTENV) {
  if (fs.existsSync(ENV_PATH)) {
    const content = fs.readFileSync(ENV_PATH, 'utf8');
    for (const line of content.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      const eq = trimmed.indexOf('=');
      if (eq === -1) continue;
      const key = trimmed.slice(0, eq).trim();
      const value = trimmed.slice(eq + 1).trim();
      if (!(key in process.env)) process.env[key] = value;
    }
  }
}

function requireValue(name) {
  const value = process.env[name];
  if (!value || !value.trim()) {
    throw new Error(
      `[config] 缺少必需配置 ${name}。\n` +
      `请把项目根目录的 .env.example 复制为 .env 并填写：${name}\n` +
      `（JWT_SECRET 可用命令生成：node -e "console.log(require('crypto').randomBytes(48).toString('hex'))"）`
    );
  }
  return value.trim();
}

function optionalInt(name, fallback) {
  const raw = process.env[name];
  if (!raw || !raw.trim()) return fallback;
  const value = Number.parseInt(raw, 10);
  return Number.isFinite(value) && value > 0 ? value : fallback;
}

const JWT_SECRET = requireValue('JWT_SECRET');
if (JWT_SECRET.length < 32) {
  throw new Error('[config] JWT_SECRET 至少需要 32 个字符，建议使用随机生成的 96 位十六进制串。');
}

const CORS_ORIGINS = (process.env.CORS_ORIGINS || '')
  .split(',')
  .map(s => s.trim())
  .filter(Boolean);

const config = {
  port: optionalInt('PORT', 3000),

  db: {
    host: process.env.DB_HOST || 'localhost',
    port: optionalInt('DB_PORT', 3306),
    user: process.env.DB_USER || 'root',
    password: process.env.DB_PASSWORD !== undefined ? process.env.DB_PASSWORD : requireValue('DB_PASSWORD'),
    database: process.env.DB_NAME || 'chuanxiang_v2',
    connectionLimit: 10,
    charset: 'utf8mb4'
  },

  jwt: {
    secret: JWT_SECRET,
    expiresIn: process.env.JWT_EXPIRES_IN || '7d'
  },

  cors: {
    origins: CORS_ORIGINS
  },

  limits: {
    jsonBody: '100kb',
    loginMaxAttempts: 5,
    loginWindowMs: 15 * 60 * 1000
  }
};

module.exports = config;
