<div align="center">

<img src="docs/screenshots/banner.png" width="720" alt="川香小馆 · 在线点单系统"/>

# 川香小馆 · 智慧点餐系统

**微信小程序 + Web 商户端 + Node.js/MySQL 全栈点餐系统**
事务 + 行级锁防超卖 · WebSocket 实时推送 · JWT 全链路鉴权 · 20 并发压测零误差

[![CI](https://github.com/lll-cf-666/chuanxiang/actions/workflows/ci.yml/badge.svg)](https://github.com/lll-cf-666/chuanxiang/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Node](https://img.shields.io/badge/node-%3E%3D18-brightgreen.svg)](https://nodejs.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-blue.svg)](https://dev.mysql.com/)
[![Express](https://img.shields.io/badge/Express-4.x-lightgrey.svg)](https://expressjs.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-ff69b4.svg)](CONTRIBUTING.md)
[![Defense](https://img.shields.io/badge/version-v1.0--defense-red.svg)](#-测试与压测)

</div>

---

## 📖 项目简介

一套**完整可运营**的餐饮点餐业务系统，而不是一个"能下单的演示页面"：

- **顾客端**：微信小程序（菜单 / 规格选择 / 购物车 / 模拟支付 / 取餐号 / 订单跟踪 / 评价）
- **商户端**：Web 后台（实时接单 / 叫号大屏 / 库存管理 / 自助加菜 / 经营统计）
- **后端**：Express REST API + WebSocket 推送中心共享 3100 端口，MySQL InnoDB 五张表
- **核心竞争力**：把并发抢购、实时通信、支付状态机、安全加固四个商用级难题全部落地并实测

<div align="center">
<img src="docs/screenshots/demo-customer.png" width="700" alt="顾客端功能演示"/>
<p><sub>顾客端：登录拦截 → 真实下单（后端计算金额）→ 订单全程可追溯，绿色横幅为后端真实返回</sub></p>
</div>

## ✨ 功能特性

### 📱 顾客端（微信小程序）

| 功能 | 说明 |
|---|---|
| 🍜 菜单浏览 | 图片、规格（辣度/加香菜）、实时售罄自动置灰 |
| 🔍 搜索直达 | 关键词即时过滤，参数化查询，注入串免疫 |
| 🛒 购物车 | 同菜同规格自动合并、库存实时截断 |
| 💳 模拟支付 | 出交易号，未付超时自动关单并返还库存 |
| 🎫 取餐号 | 支付成功即出号，订单页大字展示 |
| ↩️ 误点取消 | 未付关单 / 已付退款，库存事务内返还 |
| ⭐ 订单评价 | 1~5 星 + 评语，`order_id` 唯一约束一单一评 |

### 💻 商户端（Web 后台）

| 功能 | 说明 |
|---|---|
| 📡 实时接单 | WebSocket 毫秒级弹单 + 提示音，免刷新 |
| 📢 叫号大屏 | 一键全屏弹出「请 A013 取餐」 |
| 📦 库存管理 | 补货 +N / 精确设定，售罄状态实时广播 |
| ➕ 自助加菜 | 表单上架新菜，两端即时生效 |
| 📊 经营统计 | 今日营收 / 评分口碑 / 7 日趋势图 / 热销 Top4 |

## 🏗️ 系统架构

<div align="center">
<img src="docs/screenshots/architecture.png" width="700" alt="系统架构"/>
</div>

```mermaid
flowchart LR
    subgraph 前端层
        MP["📱 微信小程序<br/>顾客端"]
        WEB["💻 Web 商户端<br/>admin.html"]
    end
    subgraph 服务层["服务层 Express :3100"]
        REST["REST API<br/>JWT 鉴权 · 参数化 SQL"]
        TX["下单事务链<br/>FOR UPDATE · 条件扣减"]
        WS["WebSocket 推送中心<br/>心跳 · 重连 · 通道鉴权"]
    end
    subgraph 数据层["数据层 MySQL InnoDB"]
        DB[("users · dishes · orders<br/>order_items · reviews<br/>事务 + 行级锁")]
    end
    MP -->|HTTPS REST| REST
    WEB -->|HTTPS REST| REST
    WEB <-.->|实时广播| WS
    REST --> TX --> DB
    WS --> DB
```

**下单事务链**：前端购物车 → 参数清洗 → 事务内锁行校验 → 按库内价格重算总价 → 条件扣库存 → 订单落库，**全程原子**。

## 🚀 快速开始

### 环境要求

| 依赖 | 版本 | 说明 |
|---|---|---|
| Node.js | ≥ 18 | 推荐 20 LTS |
| MySQL | ≥ 8.0 | 必须 InnoDB（行级锁 + 事务） |
| 微信开发者工具 | 最新稳定版 | 仅小程序端调试需要 |

### 安装与运行

```bash
# 1. 克隆仓库
git clone https://github.com/lll-cf-666/chuanxiang.git
cd chuanxiang

# 2. 初始化数据库
mysql -u root -p < database/init.sql

# 3. 安装后端依赖
cd server && npm install

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env：DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME / JWT_SECRET(≥32字符)

# 5. 启动
node server.js
# ✔ REST API 与 WebSocket 共享 http://localhost:3000
```

访问 `http://localhost:3000` 即顾客端单页，`http://localhost:3000/admin.html` 即商户后台；
微信开发者工具导入 `miniprogram/` 目录（详情 → 本地设置 → 勾选"不校验合法域名"）。

### 演示账号

| 角色 | 账号 | 密码 |
|---|---|---|
| 顾客 | `customer` | `123456` |
| 商户 | `admin` | `123456` |

## 🧪 测试与压测

### 冒烟测试（13 项断言全通过）

```bash
node smoke.js        # 对运行中的服务发起真实 HTTP 请求，断言状态码与业务语义
```

覆盖：登录 200 / 错密码 401 / 无 Token 401 / 越权 403 / 负数数量 400 / 超库存 409 / 篡改总价后端重算 / 状态机流转 / 重复接单 409 / 库存精确递减等。

### 并发压测：防超卖

```bash
node server/test-concurrent.js
```

| 场景 | 成功 | 拒绝(409) | 库存结果 |
|---|:---:|:---:|---|
| 库存 99 · 20 人同秒买 1 | 20 | 0 | 99 → 79 精确 |
| 库存 5 · 20 人抢 | 5 | 15 | 归 0，零超卖 |
| 库存 0 · 10 人抢 | 0 | 10 | 全部拒绝 |

核心 SQL —— 行级锁 + 条件扣减两层闭环：

```sql
START TRANSACTION;
  SELECT stock FROM dishes WHERE id = ? FOR UPDATE;                 -- 锁菜品行
  UPDATE dishes SET stock = stock - ?
    WHERE id = ? AND stock >= ?;                                    -- 影响行数 0 → ROLLBACK + 409
  INSERT INTO orders (...) VALUES (...);                            -- 任何一步失败整体回滚
COMMIT;
```

<div align="center">
<img src="docs/screenshots/testing.png" width="700" alt="接口测试与压测结果"/>
</div>

## 🔒 安全设计

> 不做纸面描述，每一项都在运行中的服务上实测复现并拦截成功。

| 类别 | 措施 | 实测结果 |
|---|---|---|
| 认证 | JWT 签名会话，密钥 ≥32 字符否则拒绝启动 | 无 Token 访问 → 401 |
| 密码 | scrypt + 随机盐，`timingSafeEqual` 恒定时间比较 | 错误密码 → 401 |
| 限流 | 登录 5 次 / 15 分钟，服务端账号维度计数 | 超 5 次 → 429 |
| 注入 | 全参数化 SQL，零字符串拼接 | `' OR 1=1--` → 零命中 |
| 越权 | 顾客 Token 访问商户接口双重校验 | 403 |
| 金额 | 前端金额一律后端按库价重算 | 篡改 0.01 元 → 落库 32 元 |
| 状态机 | 条件更新单向流转 | 重复接单 / 回退 → 409 |
| XSS | 所有动态内容 HTML 转义 | `<script>` 存库仅显示文字 |

## 📡 API 一览

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| `POST` | `/api/login` | — | 登录，返回 JWT |
| `GET` | `/api/dishes` | 可选 | 菜品列表（含实时库存与规格） |
| `POST` | `/api/order` | 顾客 | 下单（事务：重算总价 + 扣库存） |
| `GET` | `/api/my/orders` | 顾客 | 我的订单（含明细快照） |
| `PUT` | `/api/orders/:id` | 商户 | 接单 / 完成 / 取消（状态机） |
| `POST` | `/api/orders/:id/review` | 顾客 | 评价（一单一评） |
| `WS` | `/ws` | 商户 | 实时广播：`new_order` / `next_call` / `stock_update`… |

## 📁 目录结构

```
chuanxiang/
├── server/              # Node.js 后端
│   ├── app.js           # Express 入口：静态托管 + 路由挂载
│   ├── routes/          # auth · menu · order · admin 四组路由
│   ├── security.js      # scrypt · JWT · 限流 · 参数校验中间件
│   ├── db.js            # 连接池 · 事务助手 · 统一错误处理
│   ├── ws.js            # WebSocket 推送中心（心跳/重连/鉴权）
│   └── test-concurrent.js  # 20 并发防超卖压测脚本
├── public/              # Web 前端（顾客单页 + 商户后台）
├── miniprogram/         # 微信小程序顾客端（原生框架）
├── database/            # init.sql 建库 / reset-demo.sql 演示数据重置
├── docs/                # 讲稿 · 检查清单 · 截图
└── smoke.js             # 13 项接口冒烟自检
```

## 🗺️ Roadmap

- [x] 事务 + 行级锁防超卖，20 并发压测零误差
- [x] WebSocket 实时推送 + 叫号大屏
- [x] 模拟支付闭环（交易号 / 重复支付 409 / 越权 403）
- [x] 经营统计 + 热销推荐
- [ ] 微信支付（`pay_txn_no` 回调位已预留，待商户资质）
- [ ] 订阅消息：接单 / 出餐主动通知
- [ ] HTTPS 部署 + 正式环境上线
- [ ] 7 日销量窗口推荐 + 会员积分

## 🤝 贡献

欢迎 Issue 与 PR，见 [CONTRIBUTING.md](CONTRIBUTING.md)。提交前请跑 `node smoke.js` 确保自检全绿。

## 📄 License

[MIT](LICENSE) © 2026 lll-cf-666

## 🙏 致谢

- [Express](https://expressjs.com/) · [MySQL](https://dev.mysql.com/) · [jsonwebtoken](https://github.com/auth0/node-jsonwebtoken) · [ws](https://github.com/websockets/ws)
- 福建省职业技能大赛「软件应用与小程序开发」赛项

<div align="center">
<sub>⭐ 觉得不错就点个 Star —— 功能是皮，事务和安全才是骨。</sub>
</div>
