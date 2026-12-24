# -*- coding: utf-8 -*-
# v3 新功能测试：菜品搜索 + 模拟支付闭环
# 覆盖：搜索匹配/注入无害/空结果；下单→待支付→支付→接单→完成；
#       未支付不可见/重复支付 409/越权支付 403/未支付取消/已支付取消
import json, urllib.request, urllib.parse, urllib.error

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
check('登录', bool(ct) and bool(at))

# ================= A. 菜品搜索 =================
s, hits = call('GET', '/api/dishes?q=' + urllib.parse.quote('肉片'))
check('搜索「肉片」2 命中', s == 200 and len(hits) == 2 and hits[0]['name'] == '水煮肉片', f"{len(hits)}")
s, hits = call('GET', '/api/dishes?q=' + urllib.parse.quote('蛋'))
check('搜索「蛋」含鸡蛋/水煮蛋', s == 200 and any('蛋' in d['name'] for d in hits), f"{[d['name'] for d in hits]}")
s, hits = call('GET', '/api/dishes?q=' + urllib.parse.quote('不存在的菜'))
check('搜索无结果 0 命中', s == 200 and len(hits) == 0)
s, hits = call('GET', '/api/dishes?q=' + urllib.parse.quote("' OR 1=1--"))
check('注入串无害化 0 命中', s == 200 and len(hits) == 0, f"len={len(hits)}")
s, all_d = call('GET', '/api/dishes')
check('空 q 返回全量', s == 200 and len(all_d) >= 7, f"{len(all_d)} dishes")

# ================= B. 支付闭环 =================
# 1. 下单 → 待支付
s, o = call('POST', '/api/order', {'items': [{'dish_id': 4, 'count': 1}]}, ct)
oid = o.get('orderId')
check('下单返回待支付', s == 200 and o.get('payStatus') == 'unpaid' and o.get('pickupNo'), f"{s} {str(o)[:80]}")
s, before = call('GET', '/api/dishes/4')
stock_reserved = before.get('stock')  # 下单即扣库存（防超卖先于支付）

# 2. 未支付订单商户不可见
s, lst = call('GET', '/api/admin/orders?page=1&pageSize=50', None, at)
visible = any(x['id'] == oid for x in lst.get('orders', []))
check('待支付单商户列表不可见', s == 200 and not visible, f"orderId={oid}")

# 3. 待支付单商户不能直接接单（状态机防住）
s, r = call('POST', '/api/admin/order/accept', {'orderId': oid}, at)
check('待支付单接单 409', s == 409, f"{s} {str(r)[:70]}")

# 4. 越权支付 403（商户替顾客支付）
s, r = call('POST', '/api/pay', {'orderId': oid}, at)
check('他人支付 403', s == 403, f"{s} {str(r)[:70]}")

# 5. 正常支付
s, r = call('POST', '/api/pay', {'orderId': oid}, ct)
txn = r.get('payTxnNo', '')
check('支付成功 + 交易号', s == 200 and txn.startswith('PAY') and r.get('payStatus') == 'paid', f"{s} txn={txn[:20]}")

# 6. 支付后商户可见 + 可接单
s, lst = call('GET', '/api/admin/orders?page=1&pageSize=50', None, at)
visible = any(x['id'] == oid for x in lst.get('orders', []))
check('已支付单商户列表可见', visible, f"orderId={oid}")
s, r = call('POST', '/api/admin/order/accept', {'orderId': oid}, at)
check('支付后接单成功', s == 200, f"{s} {str(r)[:60]}")

# 7. 重复支付 409
s, r = call('POST', '/api/pay', {'orderId': oid}, ct)
check('重复支付 409', s == 409, f"{s} {str(r)[:70]}")

# 8. 走完闭环：完成订单
s, r = call('POST', '/api/admin/order/complete', {'orderId': oid}, at)
check('完成订单', s == 200, f"{s}")

# 9. 未支付取消：不支付直接关单，库存返还
s, b2 = call('GET', '/api/dishes/2')
s, o2 = call('POST', '/api/order', {'items': [{'dish_id': 2, 'count': 1}]}, ct)
oid2 = o2.get('orderId')
s, r = call('POST', '/api/cancel', {'orderId': oid2}, ct)
check('未支付取消成功', s == 200 and '未支付' in r.get('message', ''), f"{s} {str(r)[:80]}")
s, st = call('GET', '/api/dishes/2')
check('取消后库存返还', st.get('stock') == b2.get('stock'), f"before={b2.get('stock')} after={st.get('stock')}")

# 10. 已支付取消（待接单）：原路退款文案
s, o3 = call('POST', '/api/order', {'items': [{'dish_id': 4, 'count': 1}]}, ct)
oid3 = o3.get('orderId')
call('POST', '/api/pay', {'orderId': oid3}, ct)
s, r = call('POST', '/api/cancel', {'orderId': oid3}, ct)
check('已支付取消=退款文案', s == 200 and '原路退回' in r.get('message', ''), f"{s} {str(r)[:80]}")

# 11. 支付不存在的订单 404
s, r = call('POST', '/api/pay', {'orderId': 99999}, ct)
check('支付不存在订单 404', s == 404, f"{s}")

print()
for name, verdict, detail in results:
    print(f"[{verdict}] {name}  {detail}")
fails = sum(1 for _, v, _ in results if v == 'FAIL')
print(f"===== {len(results) - fails}/{len(results)} passed =====")
if fails:
    raise SystemExit(1)
