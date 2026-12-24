# 川香小馆 · 智慧点餐系统

微信小程序 + Web 商户端 + Node.js/MySQL 全栈点餐系统。福建省职业技能大赛「软件应用与小程序开发」参赛作品。

## 技术栈

- **后端**：Node.js + Express，REST API + WebSocket 共用 3100 端口（HTTP Upgrade 协议切换）
- **数据库**：MySQL 8.0 InnoDB，5 张表（users / dishes / orders / order_items / reviews），外键关联 + 事务
- **前端**：微信小程序原生（顾客端）、单页 Web 商户端

## 核心技术点

### 1. 事务 + 行级锁防超卖

下单 = 插订单 + 插明细 + 扣库存，包在同一个事务里：

```sql
SELECT stock FROM dishes WHERE id = ? FOR UPDATE;        -- 锁菜品行
UPDATE dishes SET stock = stock - ? WHERE id = ? AND stock >= ?;  -- 条件扣减
-- 影响行数为 0 → 整体 ROLLBACK，返回 409
```

20 并发压测实测（本机）：

| 场景 | 成功 | 拒绝(409) | 结果 |
|---|---|---|---|
| 库存 99 · 20 人买 1 | 20 | 0 | 99 → 79 精确 |
| 库存 5 · 20 人抢 | 5 | 15 | 归 0 零超卖 |
| 库存 0 · 10 人抢 | 0 | 10 | 全部拒绝 |

### 2. WebSocket 实时推送

- 毫秒级弹单 + 提示音，比 30 秒轮询快三个数量级
- 可靠性三层：30s 心跳清死链 / 断线 5s 自动重连 / 30s 轮询兜底
- 安全：连接必须带 JWT，验签 + 商户角色校验才授予广播通道，匿名连接实测静默

### 3. 全链路业务闭环

下单 → 模拟支付（交易号）→ 取餐号 → 商户接单 → 叫号大屏 → 一单一评，状态机单向流转，回退/并发冲突返回 409。

### 4. 安全加固（全部实测）

- JWT 签名会话，密钥 ≥32 字符否则拒绝启动
- scrypt + 随机盐密码哈希，timingSafeEqual 恒定时间比较
- 登录限流 5 次 / 15 分钟（服务端账号维度计数）
- 全参数化 SQL（`' OR 1=1--` 实测零命中）
- 越权访问 403、动态内容 HTML 转义、数量/金额多重上限

## 目录结构

```
├── server/          Node.js 后端（Express 路由 + 中间件 + 事务）
├── public/          Web 商户端 + 顾客端单页
├── miniprogram/     微信小程序顾客端（原生框架）
├── database/        init.sql 建库脚本 / reset-demo.sql 演示数据重置
└── docs/            答辩讲稿 / 原理讲解 / 演示检查清单
```

## 快速开始

```bash
cd server
npm install
# 配置 .env（DB_HOST/DB_PORT/DB_USER/DB_PASSWORD/DB_NAME/JWT_SECRET）
node server.js     # 默认 3000 端口
```

数据库初始化：`database/init.sql`；答辩演示前重置：`database/reset-demo.sql`。

## 演示账号

| 角色 | 账号 | 密码 |
|---|---|---|
| 顾客 | customer | 123456 |
| 商户 | admin | 123456 |
