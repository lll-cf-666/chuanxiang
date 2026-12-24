-- 答辩演示前重置脚本：清空历史订单，库存回到演示值
-- 用法：mysql -uroot -p123456 chuanxiang_v2 < reset-demo.sql
-- 或在 MySQL 客户端里直接 source。TRUNCATE 会连 AUTO_INCREMENT 一起归零，
-- 清完后新订单从 #1 开始编号，演示时订单号干净好看。

SET FOREIGN_KEY_CHECKS = 0;   -- 先关外键检查，否则子表 TRUNCATE 被拦
TRUNCATE TABLE order_items;
TRUNCATE TABLE orders;
TRUNCATE TABLE reviews;       -- 评价一并清空，否则平均评分/好评率残留旧数据与演示对不上
SET FOREIGN_KEY_CHECKS = 1;

-- 库存重置为演示值：热菜少一点制造"售罄→补货"演示机会，小食放开卖
UPDATE dishes SET stock = 8  WHERE id = 1;  -- 水煮肉片（开场就是售罄态，演示补货 +10）
UPDATE dishes SET stock = 5  WHERE id = 2;  -- 香辣肉片
UPDATE dishes SET stock = 0  WHERE id = 3;  -- 麻辣香锅（第二个售罄素材）
UPDATE dishes SET stock = 50 WHERE id >= 4; -- 主食小食放开
