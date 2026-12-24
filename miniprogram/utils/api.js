// 统一请求封装：自动带 JWT、统一错误提示
const app = getApp();

function request(path, { method = 'GET', data = null } = {}) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: app.globalData.baseUrl + path,
      method,
      data,
      header: app.globalData.token
        ? { Authorization: 'Bearer ' + app.globalData.token }
        : {},
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          const msg = (res.data && res.data.error) || ('请求失败 ' + res.statusCode);
          reject(new Error(msg));
        }
      },
      fail: () => reject(new Error('网络异常：检查后端是否在 3100 端口运行'))
    });
  });
}

module.exports = { request };
