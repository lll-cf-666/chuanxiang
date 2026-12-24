'use strict';
// 并发压测：N 个请求同时抢购同一菜品，验证库存不超卖、不少卖
// 用法：node test-concurrent.js [dishId] [并发数]（默认 dish 2 / 20 并发）
const http = require('http');

const HOST = '192.168.125.228';
const PORT = 3100;
const DISH_ID = Number(process.argv[2]) || 2;
const N = Number(process.argv[3]) || 20;

function req(path, method, body, token) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const r = http.request({
      host: HOST, port: PORT, path, method,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: 'Bearer ' + token } : {}),
        ...(data ? { 'Content-Length': Buffer.byteLength(data) } : {})
      }
    }, res => {
      let buf = '';
      res.on('data', c => buf += c);
      res.on('end', () => resolve({ status: res.statusCode, body: buf }));
    });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

(async () => {
  const login = await req('/api/login', 'POST', { username: 'customer', password: '123456' });
  const token = JSON.parse(login.body).token;
  if (!token) { console.error('登录失败:', login.body); process.exit(1); }

  const before = JSON.parse((await req('/api/dishes/' + DISH_ID)).body).stock;
  console.log(`菜品 #${DISH_ID} 并发前库存: ${before}，并发 ${N} 个「各买 1 份」请求…`);

  const t0 = Date.now();
  const results = await Promise.all(
    Array.from({ length: N }, () =>
      req('/api/order', 'POST', { items: [{ dish_id: DISH_ID, count: 1, spec: '默认' }] }, token)
    )
  );
  const ms = Date.now() - t0;

  const ok = results.filter(r => r.status === 200);
  const conflict = results.filter(r => r.status === 409);
  const other = results.filter(r => r.status !== 200 && r.status !== 409);

  const after = JSON.parse((await req('/api/dishes/' + DISH_ID)).body).stock;
  console.log(`耗时 ${ms}ms`);
  console.log(`成功: ${ok.length} | 库存不足409: ${conflict.length} | 其他状态: ${other.length}`);
  other.slice(0, 3).forEach(r => console.log('  异常响应:', r.status, r.body.slice(0, 120)));
  console.log(`并发后库存: ${after}`);

  const pass = ok.length + conflict.length === N && other.length === 0
    && after === Math.max(0, before - ok.length)
    && (before >= N ? (ok.length === N && after === before - N)
                    : (ok.length === before && after === 0));
  console.log(pass ? '✅ PASS：无超卖、无少卖、无异常状态码'
                   : '❌ FAIL：存在超卖/少卖/异常，检查扣减逻辑');
  process.exit(pass ? 0 : 1);
})();
