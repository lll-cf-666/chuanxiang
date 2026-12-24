'use strict';
// WS 端到端测试 v2：验证两条断言
//  1) 带商户 token 连接 → 下单后收到 new_order 推送
//  2) 匿名连接（无 token）→ 收不到 new_order（防订单数据外泄）
// 用法：node test-ws.js
const WebSocket = require('ws');
const http = require('http');

function req(path, method, body, token) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const r = http.request({ host: '127.0.0.1', port: 3100, path, method,
      headers: { 'Content-Type': 'application/json',
                 ...(token ? { Authorization: 'Bearer ' + token } : {}),
                 ...(data ? { 'Content-Length': Buffer.byteLength(data) } : {}) } },
      res => { let b = ''; res.on('data', c => b += c); res.on('end', () => resolve(b)); });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

(async () => {
  const custToken = JSON.parse(await req('/api/login', 'POST', { username: 'customer', password: '123456' })).token;
  const merchToken = JSON.parse(await req('/api/login', 'POST', { username: 'admin', password: '123456' })).token;
  if (!custToken || !merchToken) { console.log('FAIL: 登录失败'); process.exit(1); }

  const adminWs = new WebSocket('ws://127.0.0.1:3100/ws?token=' + encodeURIComponent(merchToken));
  const anonWs = new WebSocket('ws://127.0.0.1:3100/ws');
  let adminHello = false, anonHello = false, adminGot = null, anonGot = null, orderId = null, fired = false;

  const fail = why => { console.log('FAIL: ' + why); process.exit(1); };
  // 判定：商户收到 new_order 后，再等 1.5s 确认匿名通道始终静默 → 隔离成功
  const judge = () => {
    if (adminGot !== true) return;
    console.log(`商户通道收到推送: 是（订单 #${orderId}）| 匿名通道: ${anonGot ? '竟然也收到了' : '静默（正确）'}`);
    const pass = anonGot === null || anonGot === false;
    console.log(pass
      ? 'PASS: 商户实时收到新单，匿名连接收不到商户消息'
      : 'FAIL: WS 鉴权隔离异常，匿名连接收到了商户消息');
    process.exit(pass ? 0 : 1);
  };
  adminWs.on('message', d => {
    const m = JSON.parse(d);
    if (m.type === 'hello') {
      adminHello = true;
      if (m.payload.role !== 'admin') fail('商户 token 未被识别为 admin');
    }
    if (m.type === 'new_order') {
      adminGot = true;
      orderId = m.payload.orderId;
      setTimeout(judge, 1500); // 给匿名连接 1.5s 的暴露窗口
    }
  });
  const timeout = setTimeout(() => fail('12s 内未完成双向验证（下单是否成功？）'), 12000);

  adminWs.on('error', e => fail('商户 WS error: ' + e.message));

  anonWs.on('message', d => {
    const m = JSON.parse(d);
    if (m.type === 'hello') anonHello = true;
    if (m.type === 'new_order') { anonGot = true; judge(); } // 匿名收到商户消息 = 隔离失败
  });
  anonWs.on('error', e => fail('匿名 WS error: ' + e.message));

  // 两条 hello 都到位后，下一笔真实订单（茶叶蛋 1 份）：
  // v3 支付闭环——下单不推 new_order，支付成功才推。所以下单后紧跟一笔支付，
  // 商户通道应该在支付完成那一刻收到 new_order
  const timer = setInterval(() => {
    if (adminHello && anonHello && !fired) {
      fired = true;
      clearInterval(timer);
      req('/api/order', 'POST', { items: [{ dish_id: 6, count: 1, spec: '默认' }] }, custToken)
        .then(body => {
          console.log('order resp:', body.slice(0, 90));
          const oid = JSON.parse(body).orderId;
          return req('/api/pay', 'POST', { orderId: oid }, custToken);
        })
        .then(b => console.log('pay resp:', b.slice(0, 90)));
    }
  }, 100);
})();
