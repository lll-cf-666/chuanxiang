# -*- coding: utf-8 -*-
"""答辩彩排脚本：重置库后按演示剧本完整走一遍，逐步断言。跑完自动再重置恢复干净状态。
v3 流程（下单→支付→接单→叫号→完成→评价）+ 搜索演示验证。
路由：POST /api/order、/api/pay、/api/cancel、/api/review、GET /api/dishes?q=、
      GET /api/admin/orders、POST /api/admin/order/accept|complete、POST /api/admin/dish/:id/stock、GET /api/admin/stats
"""
import json, subprocess, urllib.request, urllib.parse

BASE = 'http://localhost:3100'
PASSED = 0

def req(method, path, body=None, token=None):
    r = urllib.request.Request(BASE + path, method=method)
    if token: r.add_header('Authorization', 'Bearer ' + token)
    data = json.dumps(body).encode() if body is not None else None
    if data: r.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(r, data, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or '{}')

def check(name, cond, detail=''):
    global PASSED
    print(('[PASS] ' if cond else '[FAIL] ') + name + (('  ' + detail) if detail else ''))
    if cond: PASSED += 1

def reset():
    subprocess.run(['mysql', '-uroot', '-p123456', 'chuanxiang_v2',
                    '-e', "SET FOREIGN_KEY_CHECKS=0; TRUNCATE TABLE order_items; TRUNCATE TABLE orders; TRUNCATE TABLE reviews; SET FOREIGN_KEY_CHECKS=1;"
                          "UPDATE dishes SET stock=8 WHERE id=1; UPDATE dishes SET stock=5 WHERE id=2;"
                          "UPDATE dishes SET stock=0 WHERE id=3; UPDATE dishes SET stock=50 WHERE id>=4;"],
                   check=True, capture_output=True)

reset()
print('=== 彩排开始（库已重置）===')

# 步骤0 搜索演示：评委看「输入肉片秒出 2 道菜」
st, hits = req('GET', '/api/dishes?q=' + urllib.parse.quote('肉片'))
check('0 搜索「肉片」2 命中', st == 200 and len(hits) == 2, '%s' % [x['name'] for x in hits])

# 步骤1 菜单初始态
st, dishes = req('GET', '/api/dishes')
d = {x['id']: x for x in dishes}
check('1 菜单初始库存', st == 200 and d[1]['stock'] == 8 and d[3]['stock'] == 0 and d[2]['stock'] == 5,
      '水煮肉片=%s 麻辣香锅=%s 香辣肉片=%s' % (d[1]['stock'], d[3]['stock'], d[2]['stock']))

# 步骤2 顾客登录 + 下单（v3：下单返回待支付，先不出取餐号）
st, ct = req('POST', '/api/login', {'username': 'customer', 'password': '123456'})
ctok = ct.get('token')
st, od = req('POST', '/api/order', {'items': [{'dish_id': 1, 'count': 1}], 'note': '彩排单'}, token=ctok)
oid1 = od.get('orderId')
check('2 下单待支付', st == 200 and od.get('payStatus') == 'unpaid', 'orderId=%s 取餐号预分配=%s' % (oid1, od.get('pickupNo')))

# 步骤3 模拟支付 → 出交易号 + 取餐号，商户列表此刻可见
st, pay = req('POST', '/api/pay', {'orderId': oid1}, token=ctok)
pickup = pay.get('payTxnNo')
check('3 支付出交易号', st == 200 and pay.get('payStatus') == 'paid' and (pickup or '').startswith('PAY'),
      'txn=%s' % (pickup or '')[:22])

st, at = req('POST', '/api/login', {'username': 'admin', 'password': '123456'})
atok = at.get('token')
st, ol = req('GET', '/api/admin/orders?page=1&pageSize=50', token=atok)
olist = ol.get('orders', ol) if isinstance(ol, dict) else ol
check('4 商户看到已支付新单', st == 200 and any((o.get('orderId') == oid1 or o.get('id') == oid1) and o.get('status') == '待接单' for o in olist))

# 步骤5 接单 → 完成 → 营收
st, _ = req('POST', '/api/admin/order/accept', {'orderId': oid1}, token=atok)
st2, _ = req('POST', '/api/admin/order/complete', {'orderId': oid1}, token=atok)
st, stats = req('GET', '/api/admin/stats', token=atok)
check('5 接单完成营收更新', st == 200 and st2 == 200 and float(stats.get('todayRevenue', 0)) == 38.0,
      '今日营收=%s' % stats.get('todayRevenue'))

# 步骤6 趋势图今天有值
trend = stats.get('trend7') or []
check('6 7日趋势今日营收', bool(trend) and float(trend[-1].get('revenue', 0)) == 38.0,
      'today=%s' % (trend[-1] if trend else trend))

# 步骤7 评价 → 统计
st2, _ = req('POST', '/api/review', {'orderId': oid1, 'rating': 5, 'comment': '彩排好评'}, token=ctok)
st, stats = req('GET', '/api/admin/stats', token=atok)
check('7 评价进统计', st2 == 200 and float(stats.get('avgRating', 0)) == 5.0, '平均评分=%s' % stats.get('avgRating'))

# 步骤8 补货麻辣香锅 → 复活
st, _ = req('POST', '/api/admin/dish/3/stock', {'delta': 10}, token=atok)
st, dishes = req('GET', '/api/dishes')
d3 = [x for x in dishes if x['id'] == 3][0]
check('8 补货后售罄复活', st == 200 and d3['stock'] == 10, '麻辣香锅库存=%s' % d3['stock'])

# 步骤9 未支付关单 → 库存返还（演示「未付一键关单」）
st, od2 = req('POST', '/api/order', {'items': [{'dish_id': 2, 'count': 1}], 'note': ''}, token=ctok)
oid2 = od2.get('orderId')
st, cancel = req('POST', '/api/cancel', {'orderId': oid2}, token=ctok)
st, dishes = req('GET', '/api/dishes')
d2 = [x for x in dishes if x['id'] == 2][0]
check('9 未付关单库存返还', st == 200 and '未支付' in cancel.get('message', '') and d2['stock'] == 5,
      '香辣肉片库存=%s' % d2['stock'])

print('=== 彩排 %d/10 通过，恢复干净状态 ===' % PASSED)
reset()
st, dishes = req('GET', '/api/dishes')
d = {x['id']: x for x in dishes}
check('恢复重置', d[1]['stock'] == 8 and d[3]['stock'] == 0 and d[2]['stock'] == 5)
