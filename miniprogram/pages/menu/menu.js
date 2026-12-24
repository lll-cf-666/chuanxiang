// 点餐页：菜单 + 购物车 + 下单（接口与 Web 端完全同源）
const { request } = require('../../utils/api');
const app = getApp();

Page({
  data: {
    dishes: [],
    recommends: [],   // 热销推荐位（按销量 Top4）
    keyword: '',      // 菜品搜索关键词（防抖 300ms 后请求 /api/dishes?q=）
    loading: true,
    error: '',
    cart: {},          // key: dishId::spec -> {dish, spec, count}
    cartCount: 0,
    cartTotal: '0.00',
    showCart: false,
    specDish: null,    // 正在选规格的菜品
    specOptions: []
  },

  onShow() {
    app.onLoginReady((ok, err) => {
      if (ok) this.loadMenu();
      else { this.setData({ loading: false, error: err }); }
    });
  },

  // 搜索输入：300ms 防抖，避免每个字符打一次接口
  onSearchInput(e) {
    const kw = e.detail.value;
    this.setData({ keyword: kw });
    if (this._searchTimer) clearTimeout(this._searchTimer);
    this._searchTimer = setTimeout(() => this.loadMenu(), 300);
  },

  onSearchClear() {
    this.setData({ keyword: '' });
    if (this._searchTimer) clearTimeout(this._searchTimer);
    this.loadMenu();
  },

  async loadMenu() {
    try {
      const q = this.data.keyword.trim();
      const dishes = await request('/api/dishes' + (q ? '?q=' + encodeURIComponent(q) : ''));
      // specs 后端存逗号分隔字符串（Web 端 index.html:516 同款 split 逻辑）
      const list = dishes.map(d => {
        // specs 后端存逗号分隔字符串（全角/半角都兼容），必须放进返回对象，
        // 否则 onAddTap 拿到原始字符串、wx:for 按单字迭代成碎 chip
        const specs = d.specs ? String(d.specs).split(/[,，]/).map(s => s.trim()).filter(Boolean) : [];
        const base = getApp().globalData.baseUrl;
        return {
          ...d,
          specs,
          priceText: Number(d.price).toFixed(2),
          soldOut: d.stock <= 0,
          hasSpecs: Array.isArray(specs) && specs.length > 0,
          // 裸文件名做 URL 编码（OIP-C (1).jpg 的空格/括号真机会 404）；完整 URL 原样用
          imgSrc: /^https?:\/\//.test(d.img_url || '') ? d.img_url : base + '/images/' + encodeURIComponent(d.img_url || '')
        };
      });
      this.setData({ dishes: list, loading: false, error: '' });
      // 推荐位独立拉取：失败不影响主菜单（静默降级）
      this.loadRecommend();
    } catch (e) {
      this.setData({ loading: false, error: e.message });
    }
  },

  async loadRecommend() {
    try {
      const base = getApp().globalData.baseUrl;
      const rows = await request('/api/recommend');
      const recommends = rows.map(d => ({
        ...d,
        priceText: Number(d.price).toFixed(2),
        soldOut: d.stock <= 0,
        imgSrc: /^https?:\/\//.test(d.img_url || '') ? d.img_url : base + '/images/' + encodeURIComponent(d.img_url || '')
      }));
      this.setData({ recommends });
    } catch (e) {
      console.error('推荐位加载失败（不影响主菜单）：', e);
    }
  },

  // 加购入口：有规格的菜品先弹规格选择
  onAddTap(e) {
    const id = Number(e.currentTarget.dataset.id);
    const dish = this.data.dishes.find(d => d.id === id);
    if (!dish || dish.soldOut) return;
    if (dish.hasSpecs) {
      this.setData({ specDish: dish, specOptions: dish.specs });
    } else {
      this.addToCart(dish, '默认');
    }
  },

  onSpecPick(e) {
    const spec = e.currentTarget.dataset.spec;
    const dish = this.data.specDish;
    this.setData({ specDish: null });
    if (dish) this.addToCart(dish, spec);
  },

  onSpecCancel() { this.setData({ specDish: null }); },

  addToCart(dish, spec) {
    const key = dish.id + '::' + spec;
    const cart = { ...this.data.cart };
    if (cart[key]) cart[key].count += 1;
    else cart[key] = { dishId: dish.id, dishName: dish.name, price: Number(dish.price), spec, count: 1 };
    this._recalc(cart);
  },

  onCartMinus(e) {
    const key = e.currentTarget.dataset.key;
    const cart = { ...this.data.cart };
    if (!cart[key]) return;
    cart[key].count -= 1;
    if (cart[key].count <= 0) delete cart[key];
    this._recalc(cart);
  },

  onCartPlus(e) {
    const key = e.currentTarget.dataset.key;
    const cart = { ...this.data.cart };
    const item = cart[key];
    if (!item) return;
    const dish = this.data.dishes.find(d => d.id === item.dishId);
    if (dish && item.count >= dish.stock) {
      wx.showToast({ title: '已达库存上限', icon: 'none' });
      return;
    }
    item.count += 1;
    this._recalc(cart);
  },

  _recalc(cart) {
    const list = Object.values(cart);
    this.setData({
      cart,
      cartList: list,
      cartCount: list.reduce((s, i) => s + i.count, 0),
      cartTotal: list.reduce((s, i) => s + i.price * i.count, 0).toFixed(2)
    });
  },

  toggleCart() {
    if (this.data.cartCount > 0) this.setData({ showCart: !this.data.showCart });
  },

  closeCart() { this.setData({ showCart: false }); },

  async submitOrder() {
    if (this.data.cartCount === 0) return;
    const items = Object.values(this.data.cart)
      .map(i => ({ dish_id: i.dishId, count: i.count, spec: i.spec }));
    wx.showLoading({ title: '下单中…' });
    try {
      // 总价由后端按数据库价格重算——前端金额只做展示，这是金额铁律
      const res = await request('/api/order', { method: 'POST', data: { items } });
      wx.hideLoading();
      this.setData({ cart: {}, cartList: [], cartCount: 0, cartTotal: '0.00', showCart: false });
      wx.showModal({
        title: '订单已提交',
        content: `取餐号 ${res.pickupNo}，应付 ¥${Number(res.totalPrice).toFixed(2)}。完成支付后商家立即开做`,
        confirmText: '去支付',
        cancelText: '稍后再说',
        success: (r) => {
          if (r.confirm) wx.switchTab({ url: '/pages/orders/orders' });
        }
      });
    } catch (e) {
      wx.hideLoading();
      // 409 库存不足 / 400 参数问题 —— 后端返回的中文原因直接给用户看
      wx.showModal({ title: '下单失败', content: e.message, showCancel: false });
      this.loadMenu(); // 库存可能变了，刷新菜单
    }
  }
});
