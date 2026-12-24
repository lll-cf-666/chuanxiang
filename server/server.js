'use strict';

const http = require('http');
const { app, config, pool, auth } = require('./app');
const { initWs, clientCount } = require('./ws');
const { checkConnection } = require('./db');

async function main() {
  // 1. 启动前检查数据库连通性，连不上直接退出并给出明确提示
  try {
    await checkConnection();
    console.log('✅ 数据库连接正常');
  } catch (err) {
    console.error('❌ 无法连接数据库，请检查 .env 中的 DB_* 配置：', err.message);
    process.exit(1);
  }

  // 2. 播种演示账号（幂等，已有则跳过；密码只以 scrypt 哈希落库）
  try {
    await auth.seedDemoAccounts();
  } catch (err) {
    console.error('❌ 演示账号初始化失败（users 表不存在？请先执行 database/init.sql）：', err.message);
    process.exit(1);
  }

  // 3. 启动监听（http.createServer 包一层，让 WebSocket /ws 与 API 共享 3100 端口）
  const server = http.createServer(app);
  initWs(server);
  server.listen(config.port, () => {
    console.log(`✅ 后端服务器已启动：http://localhost:${config.port}`);
    console.log(`   顾客端：http://localhost:${config.port}/`);
    console.log(`   商家端：http://localhost:${config.port}/admin.html`);
    console.log(`   实时推送：ws://localhost:${config.port}/ws（当前连接 ${clientCount()}）`);
  });
}

// 未捕获异常兜底，避免进程静默死亡
process.on('unhandledRejection', (err) => {
  console.error('[unhandledRejection]', err);
});
process.on('uncaughtException', (err) => {
  console.error('[uncaughtException]', err);
});

main();
