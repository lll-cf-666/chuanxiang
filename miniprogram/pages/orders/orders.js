// 我的订单：复用 /api/my/orders，与 Web 端同一套接口
const { request } = require('../../utils/api');
const app = getApp();

Page({
  data: { orders: [], drafts: {}, loading: true, error: '' },

  onShow() {
    app.onLoginReady((ok, err) => {
      if (ok) this.loadOrders();
      else { this.setData({ loading: false, error: err }); }
    });
  },

  async loadOrders() {
    try {
      const res = await request('/api/my/orders');
      const statusStyle = { '待支付': 'unpaid', '待接单': 'pending', '已接单': 'accepted', '已完成': 'done', '已取消': 'cancelled' };
      // 后端字段是 create_time（v1 误写成 created_at 导致时间列空白）
      const pad = n => String(n).padStart(2, '0');
      const orders = res.orders.map(o => {
        const t = new Date(o.create_time);
        const timeText = isNaN(t) ? o.created_at
          : `${t.getFullYear()}-${pad(t.getMonth() + 1)}-${pad(t.getDate())} ${pad(t.getHours())}:${pad(t.getMinutes())}:${pad(t.getSeconds())}`;
        return {
          ...o,
          cls: statusStyle[o.status] || 'pending',
          totalText: Number(o.total_price).toFixed(2),
          timeText,
          reviewed: !!(o.rating || 0),
          rating: o.rating || 0,
          reviewComment: o.review_comment || ''
        };
      });
      this.setData({ orders, loading: false, error: '' });
    } catch (e) {
      this.setData({ loading: false, error: e.message });
    }
  },

  onPullDownRefresh() {
    this.loadOrders().then(() => wx.stopPullDownRefresh());
  },

  // ================= 订单评价（仅已完成的单） =================
  onStarTap(e) {
    const oid = e.currentTarget.dataset.oid;
    this.setData({ [`drafts.${oid}.rating`]: e.currentTarget.dataset.val });
  },

  onCommentInput(e) {
    const oid = e.currentTarget.dataset.oid;
    this.setData({ [`drafts.${oid}.comment`]: e.detail.value });
  },

  async submitReview(e) {
    const oid = e.currentTarget.dataset.oid;
    const d = this.data.drafts[oid] || {};
    if (!d.rating) {
      wx.showToast({ title: '先点星星打分', icon: 'none' });
      return;
    }
    try {
      await request('/api/review', {
        method: 'POST',
        data: { orderId: oid, rating: d.rating, comment: d.comment || '' }
      });
      wx.showToast({ title: '评价成功', icon: 'success' });
      this.loadOrders();
    } catch (err) {
      wx.showToast({ title: err.message || '评价失败', icon: 'none' });
    }
  },

  // ================= 模拟支付（仅待支付订单） =================
  // 真实上线时这一步换成 wx.requestPayment 拉起微信收银台，
  // 后端 /api/pay 换成微信支付回调验签，其余状态机不动
  payOrder(e) {
    const oid = e.currentTarget.dataset.oid;
    const order = this.data.orders.find(o => o.id === oid);
    wx.showModal({
      title: '模拟支付',
      content: `订单 #${oid} 应付 ¥${order ? order.totalText : ''}，确认支付吗？`,
      confirmColor: '#00B894',
      success: async (r) => {
        if (!r.confirm) return;
        wx.showLoading({ title: '支付中…' });
        try {
          const res = await request('/api/pay', { method: 'POST', data: { orderId: oid } });
          wx.hideLoading();
          wx.showToast({ title: '支付成功', icon: 'success' });
          if (res.payTxnNo) console.log('支付交易号:', res.payTxnNo);
          this.loadOrders();
        } catch (err) {
          wx.hideLoading();
          wx.showModal({ title: '支付失败', content: err.message || '请稍后重试', showCancel: false });
          this.loadOrders();
        }
      }
    });
  },

  // ================= 取消订单（待支付/待接单可取消，库存自动返还） =================
  cancelOrder(e) {
    const oid = e.currentTarget.dataset.oid;
    const order = this.data.orders.find(o => o.id === oid);
    wx.showModal({
      title: '取消订单',
      content: order && order.status === '待支付'
        ? '这单还没付款，取消后将直接关闭。'
        : '确定取消这单吗？支付金额将原路退回。',
      confirmColor: '#c0392b',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await request('/api/cancel', { method: 'POST', data: { orderId: oid } });
          wx.showToast({ title: '已取消', icon: 'success' });
          this.loadOrders();
        } catch (err) {
          wx.showToast({ title: err.message || '取消失败', icon: 'none' });
          this.loadOrders();
        }
      }
    });
  }
});
