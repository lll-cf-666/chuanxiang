// 川香小馆小程序 · 全局逻辑
// 后端零改动：本小程序只是现有 REST 接口的另一个展示层
App({
  globalData: {
    token: '',
    nickname: '',
    baseUrl: 'http://192.168.125.228:3100' // 本机 WLAN 局域网 IP + v3 端口 3100
  },

  _loginWaiters: [],

  onLaunch() {
    this.ensureLogin();
  },

  // 登录一次、全端复用：拿到 JWT 存 storage，页面通过 waiter 等待登录完成
  ensureLogin() {
    const token = wx.getStorageSync('token');
    if (token) {
      this.globalData.token = token;
      this._flushWaiters(true);
      return;
    }
    wx.request({
      url: this.globalData.baseUrl + '/api/login',
      method: 'POST',
      data: { username: 'customer', password: '123456' },
      success: (res) => {
        if (res.statusCode === 200 && res.data.token) {
          this.globalData.token = res.data.token;
          this.globalData.nickname = res.data.nickname;
          wx.setStorageSync('token', res.data.token);
          this._flushWaiters(true);
        } else {
          this._flushWaiters(false, (res.data && res.data.error) || '登录失败');
        }
      },
      fail: () => this._flushWaiters(false, '后端未启动或地址不对（检查 baseUrl）')
    });
  },

  _flushWaiters(ok, err) {
    const list = this._loginWaiters.splice(0);
    list.forEach(fn => fn(ok, err));
  },

  // 页面入口统一调这个：登录好了再拉数据
  onLoginReady(cb) {
    if (this.globalData.token) { cb(true); return; }
    this._loginWaiters.push(cb);
    if (this._loginWaiters.length === 1) this.ensureLogin();
  }
});
