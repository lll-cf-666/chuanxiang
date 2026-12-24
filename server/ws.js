'use strict';

// WebSocket 推送中心：与 Express 共享同一个 HTTP server（路径 /ws）。
// 鉴权：连接时带 &token=JWT，验签后 role=merchant 才授予 admin 通道——
// 商户消息（新单/叫号/评价/库存）只发给 admin，匿名连接收不到（防订单数据外泄）。
// 轮询（admin.html 每 30s loadOrders）保留作降级兜底，WS 是主通道。

const { WebSocketServer } = require('ws');
const { verifyToken } = require('./security');

let wss = null;

function initWs(httpServer) {
  wss = new WebSocketServer({ server: httpServer, path: '/ws' });

  wss.on('connection', (socket, req) => {
    const url = new URL(req.url, 'http://localhost');
    socket.role = 'customer';
    const token = url.searchParams.get('token');
    if (token) {
      try {
        const user = verifyToken(token);
        if (user.role === 'merchant') socket.role = 'admin';
      } catch (err) { /* token 无效：按匿名顾客处理，不发商户消息 */ }
    }
    socket.isAlive = true;
    socket.on('pong', () => { socket.isAlive = true; });
    // 单连接异常只断这一条，不影响服务
    socket.on('error', () => {});
    socket.send(JSON.stringify({ type: 'hello', payload: { role: socket.role }, ts: Date.now() }));
  });

  // 心跳：30s 一轮，两轮没 pong 的连接直接清掉
  const timer = setInterval(() => {
    if (!wss) return;
    wss.clients.forEach((s) => {
      if (!s.isAlive) { s.terminate(); return; }
      s.isAlive = false;
      s.ping();
    });
  }, 30000);
  timer.unref();

  return wss;
}

// 广播：默认只发给商户通道（target='admin'）；target='all' 发全员
// msg 形如 { type, payload, ts }
function broadcast(type, payload, target) {
  if (!wss) return;
  const msg = JSON.stringify({ type, payload, ts: Date.now() });
  const adminOnly = target !== 'all';
  wss.clients.forEach((s) => {
    if (s.readyState !== 1 /* WebSocket.OPEN */) return;
    if (adminOnly && s.role !== 'admin') return;
    s.send(msg);
  });
}

function clientCount() {
  return wss ? wss.clients.size : 0;
}

module.exports = { initWs, broadcast, clientCount };
