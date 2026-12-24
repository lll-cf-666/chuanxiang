-- ============================================================
-- 川香小馆 · 在线点单系统 v2 初始化脚本
-- 用法：mysql -u root -p --default-character-set=utf8mb4 < database/init.sql
-- （必须带 --default-character-set=utf8mb4，否则中文默认值会报 Invalid default value）
-- 说明：使用独立数据库 chuanxiang_v2，不影响 v1 的 chuanxiang 库
-- ============================================================

CREATE DATABASE IF NOT EXISTS chuanxiang_v2
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE chuanxiang_v2;

-- ------------------------------------------------------------
-- 用户表：密码只存 scrypt 哈希（scrypt$salt$hash），绝不存明文
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id INT NOT NULL AUTO_INCREMENT,
  username VARCHAR(50) NOT NULL,
  password_hash VARCHAR(255) NOT NULL COMMENT 'scrypt$salt$hash',
  role ENUM('customer','merchant') NOT NULL DEFAULT 'customer',
  nickname VARCHAR(50) NOT NULL,
  create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ------------------------------------------------------------
-- 菜品表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dishes (
  id INT NOT NULL AUTO_INCREMENT,
  name VARCHAR(50) NOT NULL,
  price DECIMAL(10,2) NOT NULL,
  stock INT DEFAULT '0',
  img_url VARCHAR(200) DEFAULT NULL,
  specs VARCHAR(100) DEFAULT NULL COMMENT '逗号分隔的规格',
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 演示菜品（带 id 幂等插入，重复执行不会产生重复数据）
-- img_url 只存文件名，前端统一拼 images/ 前缀
INSERT IGNORE INTO dishes (id, name, price, stock, img_url, specs) VALUES
(1,'水煮肉片',38.00,5,'9681.jpg_wh860.jpg','微辣,中辣,特辣,加香菜'),
(2,'香辣肉片',32.00,10,'xianglaroupian_2727197.jpg','微辣,中辣,特辣'),
(3,'麻辣香锅',45.00,2,'9616.jpg_wh860.jpg','微辣,中辣,特辣,加香菜'),
(4,'沙县鸡腿饭',18.00,20,'1676782028458752.jpg','默认'),
(5,'鸡蛋羹',3.00,50,'OIP-C (1).jpg','默认'),
(6,'茶叶蛋',2.00,50,'OIP-C.jpg','默认'),
(7,'水煮蛋',2.00,50,'17199636_155355598127_2.jpg','默认');

-- ------------------------------------------------------------
-- 订单表：增加 user_id 外键与索引
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT DEFAULT NULL,
  total_price DECIMAL(10,2) DEFAULT NULL,
  status VARCHAR(20) DEFAULT '待接单',
  pay_status VARCHAR(20) NOT NULL DEFAULT 'paid',  -- unpaid=待支付 / paid=已支付（v3 支付闭环）
  pay_txn_no VARCHAR(32) DEFAULT NULL,             -- 模拟支付交易号（线上=微信支付 transaction_id）
  create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_orders_user (user_id),
  CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ------------------------------------------------------------
-- 订单明细表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
  id INT NOT NULL AUTO_INCREMENT,
  order_id INT DEFAULT NULL,
  dish_id INT DEFAULT NULL,
  spec VARCHAR(50) DEFAULT NULL,
  count INT DEFAULT '1',
  PRIMARY KEY (id),
  KEY order_id (order_id),
  KEY dish_id (dish_id),
  CONSTRAINT order_items_ibfk_1 FOREIGN KEY (order_id) REFERENCES orders (id),
  CONSTRAINT order_items_ibfk_2 FOREIGN KEY (dish_id) REFERENCES dishes (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 说明：演示账号（admin / customer）由后端首次启动时自动创建，
-- 密码为 scrypt 哈希，不在 SQL 里落明文。
