'use strict';

// 取餐号生成：A + 3 位全局订单号（A007）
// 派生式天然唯一、零竞态；每日重置版本可换成当日计数 + 唯一索引，接口不变
module.exports = function pickupNo(orderId) {
  return 'A' + String(orderId).padStart(3, '0');
};
