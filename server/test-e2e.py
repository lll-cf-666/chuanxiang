# -*- coding: utf-8 -*-
# 端到端回归测试：全接口逐条打真实 HTTP，断言状态码与关键字段
# 路由事实：登录 /api/login（账号 customer/admin）；菜单 /api/dishes；
# 下单 POST /api/order；商户操作 /api/admin/order/accept|complete（body orderId）；
# 库存 /api/admin/dish/:id/stock；叫号 /api/admin/call-number；统计 /api/admin/stats；
# 我的订单 /api/my/orders；评价 POST /api/review
import json, urllib.request, urllib.error

BASE = 'http://127.0.0.1:3100'
results = []

def call(method, path, body=None, token=None, raw=False):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=10) as r:
            payload = r.read().decode()
            return r.status, (payload if raw else json.loads(payload) if payload else {})
    except urllib.error.HTTPError as e:
        payload = e.read().decode()
        try: payload = json.loads(payload)
        except Exception: pass
        return e.code, payload

def check(name, cond, detail=''):
    results.append((name, 'PASS' if cond else 'FAIL', detail))

# 1) 登录
s, cust = call('POST', '/api/login', {'username': 'customer', 'password': '123456'})
check('顾客登录', s == 200 and cust.get('token'), f"{s} {str(cust)[:80]}")
ct = cust.get('token', '')
s, admin = call('POST', '/api/login', {'username': 'admin', 'password': '123456'})
check('商户登录', s == 200 and admin.get('token'), f"{s}")
at = admin.get('token', '')
s, bad = call('POST', '/api/login', {'username': 'customer', 'password': 'wrong'})
check('错密码被拒', s in (401, 403, 429), f"{s} {bad}")

# 2) 菜单 / 推荐
s, menu = call('GET', '/api/dishes')
check('菜单列表', s == 200 and len(menu if isinstance(menu, list) else menu.get('dishes', [])) >= 5, f"{s}")
s, rec = call('GET', '/api/recommend')
check('热销推荐', s == 200 and len(rec) == 4, f"{s} len={len(rec) if isinstance(rec,list) else '?'}")

# 3) 下单边界
s, r = call('POST', '/api/order', {'items': []}, ct)
check('空单 400', s == 400, f"{s} {r}")
s, r = call('POST', '/api/order', {'items': [{'dish_id': 1, 'count': 0}]}, ct)
check('count=0 400', s == 400, f"{s} {r}")
s, r = call('POST', '/api/order', {'items': [{'dish_id': 9999, 'count': 1}]}, ct)
check('假菜品 400', s == 400, f"{s} {r}")
s, r = call('POST', '/api/order', {'items': [{'dish_id': 1, 'count': 1}]}, 'BAD.TOKEN.X')
check('假 token 403', s == 403, f"{s} {r}")
s, r = call('POST', '/api/order', {'items': [{'dish_id': 1, 'count': 1}]})
check('无 token 401', s == 401, f"{s} {r}")

# 4) 正常下单 + 全生命周期（v3 支付闭环：下单→支付→接单→叫号→完成）
s, r = call('POST', '/api/order', {'items': [{'dish_id': 4, 'count': 1}]}, ct)
ok = s == 200 and r.get('pickupNo')
oid = r.get('orderId') if ok else None
check('正常下单+取餐号', bool(ok), f"{s} {str(r)[:100]}")
s, r9 = call('POST', '/api/pay', {'orderId': oid}, ct) if oid else (0, '')
check('模拟支付', s == 200, f"{s} {str(r9)[:80]}")
s, r2 = call('POST', '/api/admin/order/accept', {'orderId': oid}, at) if oid else (0, '')
check('商户接单', s == 200, f"{s} {str(r2)[:80]}")
s, r3 = call('POST', '/api/admin/order/accept', {'orderId': oid}, at) if oid else (0, '')
check('重复接单 409', s == 409, f"{s} {str(r3)[:80]}")
s, r4 = call('POST', '/api/admin/call-number', {'orderId': oid}, at) if oid else (0, '')
check('已接单可叫号', s == 200, f"{s} {str(r4)[:80]}")
s, r5 = call('POST', '/api/admin/order/complete', {'orderId': oid}, at) if oid else (0, '')
check('订单完成', s == 200, f"{s} {str(r5)[:80]}")
s, r6 = call('POST', '/api/review', {'orderId': oid, 'rating': 5, 'comment': '回归测试好评'}, ct) if oid else (0, '')
check('完成单可评价', s == 200, f"{s} {str(r6)[:80]}")
s, r7 = call('POST', '/api/review', {'orderId': oid, 'rating': 3, 'comment': 'x'}, ct) if oid else (0, '')
check('重复评价 409', s == 409, f"{s} {str(r7)[:80]}")
s, r8 = call('POST', '/api/review', {'orderId': oid, 'rating': 9}, ct) if oid else (0, '')
check('评分越界 400', s == 400, f"{s} {str(r8)[:80]}")

# 5) 越权与状态机
s, r9 = call('POST', '/api/review', {'orderId': 1, 'rating': 5}, at) if oid else (0, '')
check('商户替评 403', s == 403, f"{s} {str(r9)[:80]}")
s, r10 = call('POST', '/api/admin/call-number', {'orderId': oid}, at) if oid else (0, '')
check('已完成单叫号 409', s == 409, f"{s} {str(r10)[:80]}")
s, r11 = call('POST', '/api/admin/dish/2/stock', {'delta': 3}, ct) if oid else (0, '')
check('顾客动库存 403', s == 403, f"{s} {str(r11)[:80]}")

# 6) 我的订单带评价字段
s, mine = call('GET', '/api/my/orders', token=ct) if oid else (0, '')
mlist = mine.get('orders', mine) if isinstance(mine, dict) else mine
last = mlist[0] if isinstance(mlist, list) and mlist else {}
check('订单列表含评价', s == 200 and last.get('rating') == 5, f"{s} rating={last.get('rating')}")

# 7) 统计
s, st = call('GET', '/api/admin/stats', token=at) if oid else (0, '')
check('经营统计', s == 200 and 'todayRevenue' in st, f"{s} {str(st)[:120]}")

fails = [r for r in results if r[1] == 'FAIL']
for name, verdict, detail in results:
    print(f"[{verdict}] {name}  {detail}")
print(f"\n===== {len(results)-len(fails)}/{len(results)} passed =====")
