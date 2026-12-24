'use strict';

const express = require('express');
const config = require('./config');
const { pool } = require('./db');
const security = require('./security');
const auth = require('./routes/auth');
const menu = require('./routes/menu');
const order = require('./routes/order');
const admin = require('./routes/admin');

const app = express();

app.disable('x-powered-by');
app.use(express.json({ limit: config.limits.jsonBody }));

// CORS 白名单：前端由本服务托管（同源），默认不需要；分开部署时在 .env 里配置
if (config.cors.origins.length > 0) {
  app.use((req, res, next) => {
    const origin = req.headers.origin;
    if (origin && config.cors.origins.includes(origin)) {
      res.setHeader('Access-Control-Allow-Origin', origin);
      res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
      res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    }
    if (req.method === 'OPTIONS') return res.sendStatus(204);
    next();
  });
}

// ================= API 路由 =================
app.use('/api', auth.router);
app.use('/api', menu);
app.use('/api', order);
app.use('/api', require('./routes/review'));
app.use('/api/admin', admin);

// ================= 静态资源（前端同源托管，接口全走相对路径） =================
app.use(express.static(require('path').join(__dirname, '..', 'public')));

// ================= 404 =================
app.use((req, res) => {
  res.status(404).json({ error: '接口不存在' });
});

// ================= 统一错误处理 =================
// 业务错误（AppError）返回真实提示；系统错误只给通用提示，细节记服务端日志（v1 会把 err.message 直接暴露）
app.use((err, req, res, next) => { // eslint-disable-line no-unused-vars
  const status = err && err.status ? err.status : 500;
  if (status >= 500) {
    console.error(`[error] ${req.method} ${req.originalUrl}`, err);
  }
  res.status(status).json({
    error: status >= 500 ? '服务器开小差了，请稍后再试' : (err.message || '请求失败')
  });
});

module.exports = { app, config, pool, security, auth };
