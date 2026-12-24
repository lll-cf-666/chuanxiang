# -*- coding: utf-8 -*-
# 新功能测试：顾客取消待接单订单 + 商户新增菜品
import json, urllib.request, urllib.error

BASE = 'http://127.0.0.1:3100'

def call(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=10) as r:
            p = r.read().decode()
            return r.status, json.loads(p) if p else {}
    except urllib.error.HTTPError as e:
        p = e.read().decode()
        try: p = json.loads(p)
        except Exception: pass
        return e.code, p

results = []
def check(name, cond, detail=''):
    results.append((name, 'PASS' if cond else 'FAIL', detail))

s, cust = call('POST', '/api/login', {'username': 'customer', 'password': '123456'})
ct = cust.get('token', '')
s, admin = call('POST', '/api/login', {'username': 'admin', 'password': '123456'})
at = admin.get('token', '')

# --- 取消订单 ---
s, o = call('POST', '/api/order', {'items': [{'dish_id': 4, 'count': 2}]}, ct)
oid = o.get('orderId')
check('下单用于取消', s == 200 and oid, f"{s} {str(o)[:90]}")
s, st_before = call('GET', '/api/dishes/4')
stock_before = st_before.get('stock')

s, r = call('POST', '/api/cancel', {'orderId': oid}, at)
check('商户代取消 403', s == 403, f"{s} {r}")
s, r = call('POST', '/api/cancel', {'orderId': oid}, ct)
check('顾客取消成功', s == 200 and r.get('message', '').find('返还') >= 0, f"{s} {str(r)[:110]}")
s, st_after = call('GET', '/api/dishes/4')
check('库存返还 +2', st_after.get('stock') == stock_before + 2,
      f"before={stock_before} after={st_after.get('stock')}")
s, r = call('POST', '/api/cancel', {'orderId': oid}, ct)
check('重复取消 409', s == 409, f"{s} {r}")

# 已接单的单不能取消（v3：下单后需先支付，商户才会接单）
s, o2 = call('POST', '/api/order', {'items': [{'dish_id': 4, 'count': 1}]}, ct)
oid2 = o2.get('orderId')
call('POST', '/api/pay', {'orderId': oid2}, ct)
call('POST', '/api/admin/order/accept', {'orderId': oid2}, at)
s, r = call('POST', '/api/cancel', {'orderId': oid2}, ct)
check('已接单取消 409', s == 409, f"{s} {r}")
# 收尾：完成这单，保持演示库整洁
call('POST', '/api/admin/order/complete', {'orderId': oid2}, at)

# --- 新增菜品 ---
import subprocess
# 先清历史测试残留（多次跑测试会留多条冰粉），保证幂等
subprocess.run(['mysql', '-uroot', '-p123456', 'chuanxiang_v2', '-e',
                "DELETE FROM dishes WHERE name='冰粉';"], capture_output=True)
s, r = call('POST', '/api/admin/dish', {'name': '', 'price': 10}, at)
check('空菜名 400', s == 400, f"{s} {r}")
s, r = call('POST', '/api/admin/dish', {'name': '冰粉', 'price': 99999}, at)
check('价格越界 400', s == 400, f"{s} {r}")
s, r = call('POST', '/api/admin/dish', {'name': '冰粉', 'price': 10.5, 'stock': 20, 'specs': '红糖,水果'}, at)
check('新增菜品成功', s == 200 and r.get('dish', {}).get('id'), f"{s} {str(r)[:130]}")
new_id = r.get('dish', {}).get('id')
s, r = call('POST', '/api/admin/dish', {'name': '冰粉', 'price': 10}, ct)
check('顾客加菜 403', s == 403, f"{s} {r}")
s, menu = call('GET', '/api/dishes')
names = [d.get('name') for d in (menu if isinstance(menu, list) else menu.get('dishes', []))]
check('菜单含新菜', '冰粉' in names, f"{names}")

# 测试自清理：删掉测试加的冰粉，菜单回到 7 道菜（演示库不留裂图菜）
import subprocess
try:
    subprocess.run(['mysql', '-uroot', '-p123456', 'chuanxiang_v2', '-e',
                    f"DELETE FROM dishes WHERE id={new_id};"],
                   check=True, capture_output=True)
    print('[CLEANUP] 测试菜品已删除 id=%s' % new_id)
except Exception as e:
    print('[CLEANUP-SKIP]', e)

for name, verdict, detail in results:
    print(f"[{verdict}] {name}  {detail}")
fails = [x for x in results if x[1] == 'FAIL']
print(f"\n===== {len(results)-len(fails)}/{len(results)} passed =====")
