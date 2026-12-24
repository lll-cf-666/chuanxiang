# -*- coding: utf-8 -*-
"""项目思维导图 v3：先布局测量→画连线（下层、浅色）→再画节点（上层），线不盖字。"""
from PIL import Image, ImageDraw, ImageFont

W, H = 5760, 4460
img = Image.new('RGB', (W, H), (250, 247, 242))
DREAL = ImageDraw.Draw(img)
DD = DREAL  # 当前绘制目标（布局阶段切到临时画布）

def F(sz, bold=False):
    return ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if bold else
                              r'C:\Windows\Fonts\msyh.ttc', sz)

PAL = {
    'A': ((196, 74, 58),  (248, 231, 227)),
    'B': ((202, 118, 38), (250, 236, 219)),
    'C': ((43, 102, 156), (226, 238, 249)),
    'D': ((64, 128, 90),  (227, 243, 233)),
    'E': ((128, 74, 156), (240, 231, 248)),
}
BG = (250, 247, 242)

def mix(c, t=0.55):
    """分支色与背景混合 → 浅色连线"""
    return tuple(int(c[i] * (1 - t) + BG[i] * t) for i in range(3))

def node(x, y, w, title, details, color, fill, sz_t, sz_d, center=False, member=False):
    widths = []
    tb = DD.textbbox((0, 0), title, font=F(sz_t, True))
    widths.append(('title', title, sz_t, tb[2]))
    hh = sz_t + 14
    for t in details:
        tb = DD.textbbox((0, 0), t, font=F(sz_d))
        widths.append(('d', t, sz_d, tb[2]))
        hh += sz_d + 8
    bh = hh + 24
    bw = max(w, max(x2 for _, _, _, x2 in widths) + 48)
    x1, y1 = x + bw, y + bh
    if center:
        DD.rounded_rectangle([x - 8, y - 8, x1 + 8, y1 + 8], 30, fill=(60, 40, 36))
    DD.rounded_rectangle([x, y, x1, y1], 24, fill=fill, outline=color,
                         width=4 if center else 3)
    if member:
        DD.rectangle([x + 2, y + 6, x + 10, y1 - 6], fill=color)
    cy = y + 12
    for kind, t, sz, tw in widths:
        f = F(sz, bold=(kind == 'title'))
        if center:
            DD.text((x + (bw - tw) / 2, cy), t, font=f, fill=(255, 255, 255))
        else:
            DD.text((x + 26, cy), t, font=f,
                    fill=(95, 92, 88) if kind == 'd' else (40, 38, 36))
        cy += (sz + 8) if kind == 'd' else (sz + 6)
    return (x, y, x1, y1)

def bez(p1, p2, c, width=4):
    (x1, y1), (x2, y2) = p1, p2
    mx = (x1 + x2) / 2
    pts = []
    for i in range(31):
        t = i / 30
        bx = (1-t)**3*x1 + 3*(1-t)**2*t*mx + 3*(1-t)*t**2*mx + t**3*x2
        by = (1-t)**3*y1 + 3*(1-t)**2*t*y1 + 3*(1-t)*t**2*y2 + t**3*y2
        pts.append((bx, by))
    DD.line(pts, fill=c, width=width)

# ---------- 数据 ----------
A_SUBS = [
    ('菜单浏览', ['看菜 / 选规格辣度 / 售罄自动置灰 / 热销 Top4 推荐位']),
    ('购物车', ['加减自动合并；显示库存上限，超了不让加']),
    ('下单 + 模拟支付', ['价格由后端重算（不信前端）；支付出 PAY 交易号 + 取餐号 A013']),
    ('订单跟踪', ['轮询查状态：待支付→已接单→已完成；没付款可一键关单']),
    ('评价闭环', ['五星 + 评语写库，平均分汇入商户统计']),
]
B_SUBS = [
    ('实时弹单', ['顾客付款那一秒，大屏弹出订单 + 提示音（毫秒级）']),
    ('接单 / 完成', ['状态机单向流转，想回退？409 拒绝']),
    ('叫号大屏', ['一键全屏「请 A013 取餐」+ 双声提示']),
    ('库存管理', ['补货 / 设定 / 售罄一键切换，补货后售罄自动复活']),
    ('经营统计', ['今日单量 / 营收 / 评分 / 好评率 / 近 7 日趋势图']),
]
C_SUBS = [
    ('登录 user.js', ['scrypt 加盐存密码；签发 JWT 令牌（7 天过期）']),
    ('菜单 menu.js', ['列表 / 热销 Top4 / 搜索 = 参数化 SQL（注入免疫）']),
    ('订单 order.js', ['心脏：事务 + 行级锁；不信前端，重新算总价']),
    ('支付 / 取消', ['查票还查人（别人的单 403）；重复支付 409']),
    ('商户接口 admin*.js', ['接单 / 完成 / 补货 / 统计汇总查询']),
    ('WebSocket ws.js', ['推送中枢：支付成功事件 → 秒推商户大屏']),
]
D_SUBS = [
    ('users 账号表', ['顾客 + 商户账号；密码只存哈希乱码']),
    ('dishes 菜品表', ['菜名 / 价格 / 规格 / 库存 / 售罄标志 / 销量']),
    ('orders 订单主表', ['总价 / 状态（状态机）/ 取餐号 / 支付交易号']),
    ('order_items 明细表', ['哪个订单买了哪道菜、几份、当时单价']),
    ('reviews 评价表', ['星级 + 评语；唯一约束 = 一单只能评一次']),
]
E_GROUPS = [
    ('防超卖 = 事务 + 行级锁', [
        ('事务 Transaction', ['把「查库存→扣库存→写订单」打包成整体（银行转账类比：',
                              '两步要么全成、要么全撤销）；ACID = 原子/一致/隔离/持久']),
        ('行级锁 FOR UPDATE', ['悲观锁 = 假设一定有人抢，先锁这行再操作（厕所占坑类比：',
                              '先反锁门，后来者排队）；行级 = 只锁一件菜，互不排队']),
    ]),
    ('安全六件套', [
        ('JWT', ['防伪手环：内容改一个字、签名（钢印）就对不上 = 作废；',
                 '服务器不用记任何东西（无状态），解决 HTTP「健忘」']),
        ('scrypt 加盐哈希', ['密码只存搅碎后的乱码（单向不可逆）；盐 = 每人混随机串，',
                            '彩虹表查表失效；scrypt 故意又慢又吃内存 → 穷举变千年']),
        ('参数化 SQL', ['填空题原理：题目提前印好，用户输入只能填进空格当「数据」，',
                        '永远成不了「代码」→ 注入免疫']),
        ('越权校验 403', ['检票还查名字：先核对这条数据是不是你的令牌名下的，',
                          '不是 → 403；堵住 IDOR 高频漏洞']),
        ('登录限流', ['输错 5 次锁 15 分钟的计数闸机：穷举每 15 分钟只有',
                      '5 次机会 → 数学上不可行']),
        ('HTML 转义防 XSS', ['道具刀缠胶带：< > 替换成 &lt; 等替身，浏览器只显示',
                             '不执行，<script> 变成一行无害文字']),
    ]),
    ('实时推送三保险', [
        ('WebSocket 长连接', ['电话 vs 短信：HTTP 问完就挂；WS 握手后一直不断线，',
                              '双方随时开口 → 「付款那一秒商户立刻知道」']),
        ('心跳 30 秒', ['定期喂流量，防路由器/防火墙把闲置连接悄悄掐掉']),
        ('断线 5 秒自动重连', ['断了自己重拨；重拨后先补拉订单，一个不漏']),
        ('轮询 30 秒兜底', ['电话之外每 30s 发条短信确认；最差延迟 30s，永远有保底']),
    ]),
]

RX_MAIN, RX_SUB, RW_MAIN, RW_SUB = 3480, 4300, 740, 1400
LX_MAIN_R = 3060

def layout():
    """在当前 DD 上绘制全部节点，返回连线所需 box"""
    a_main, a_subs, ya = right_column(RX_MAIN, RX_SUB, 'A',
        '① 顾客端 · 微信小程序（顾客看见的店面）', A_SUBS, 300)
    e_main, e_subs, ye = e_column(RX_MAIN, RX_SUB,
        '⑤ 三大核心技术（答辩重点 · 每个词都有人话版）', E_GROUPS, ya + 70)
    b_main, b_subs, yb = right_column(RX_MAIN, RX_SUB, 'B',
        '② 商户端 · Web 大屏（老板的操作台）', B_SUBS, ye + 70)
    c_main, c_subs, yc = left_column('C', '③ 后端 · Node.js（所有业务规则的大脑）', C_SUBS, 1500)
    d_main, d_subs, yd = left_column('D', '④ 数据库 · MySQL（账本仓库，5 张表）', D_SUBS, yc + 90)
    cb = node(1180, 1900, 700, '川香小馆',
              ['智慧点餐系统', '小程序 + Web 大屏 + Node.js + MySQL',
               'WebSocket 实时推送', '一条订单的全链路实时闭环'],
              (60, 40, 36), (84, 60, 54), 54, 30, center=True)
    return dict(a=a_main, e=e_main, b=b_main, c=c_main, d=d_main, cb=cb,
                a_subs=a_subs, b_subs=b_subs, c_subs=c_subs, d_subs=d_subs, e_subs=e_subs,
                yb=yb)

def right_column(x_main, x_sub, key, title, subs, y):
    c, fill = PAL[key]
    main_b = node(x_main, y, RW_MAIN, title, [], c, fill, 34, 30)
    yy = main_b[3] + 34
    sub_boxes = []
    for t, dets in subs:
        b = node(x_sub, yy, RW_SUB, t, dets, c, (252, 250, 246), 28, 25)
        sub_boxes.append((b, False))
        yy = b[3] + 22
    return main_b, sub_boxes, yy

def e_column(x_main, x_sub, title, groups, y):
    c, fill = PAL['E']
    main_b = node(x_main, y, RW_MAIN, title, [], c, fill, 34, 30)
    yy = main_b[3] + 34
    boxes = []
    for gt, members in groups:
        gb = node(x_sub, yy, RW_SUB, gt, [], c, fill, 28, 25)
        boxes.append((gb, 'group'))
        yy = gb[3] + 14
        for t, dets in members:
            mb = node(x_sub + 56, yy, RW_SUB - 56, t, dets, c, (255, 253, 250), 27, 25, member=True)
            boxes.append((mb, 'member'))
            yy = mb[3] + 18
        yy += 14
    return main_b, boxes, yy

def left_column(key, title, subs, y):
    c, fill = PAL[key]
    tb = DD.textbbox((0, 0), title, font=F(34, True))
    bw = max(760, tb[2] + 48)
    main_b = node(LX_MAIN_R - bw, y, bw, title, [], c, fill, 34, 30)
    yy = main_b[3] + 34
    sub_boxes = []
    for t, dets in subs:
        tb2 = DD.textbbox((0, 0), t, font=F(28, True))
        tbb = DD.textbbox((0, 0), dets[0], font=F(25))
        sbw = max(1100, tb2[2] + 48, tbb[2] + 48)
        b = node(LX_MAIN_R - sbw, yy, sbw, t, dets, c, (252, 250, 246), 28, 25)
        sub_boxes.append(b)
        yy = b[3] + 22
    return main_b, sub_boxes, yy

def ar(box): return (box[0], (box[1] + box[3]) / 2)
def al(box): return (box[2], (box[1] + box[3]) / 2)

# ===== 第一遍：临时画布上测量布局 =====
tmp = Image.new('RGB', (8, 8))
DD = ImageDraw.Draw(tmp)
BX = layout()

# ===== 连线（真画布，浅色，在节点下层） =====
DD = DREAL
bez(al(BX['cb']), ar(BX['a']), mix(PAL['A'][0]), width=6)
bez(al(BX['cb']), ar(BX['e']), mix(PAL['E'][0]), width=6)
bez(al(BX['cb']), ar(BX['b']), mix(PAL['B'][0]), width=6)
bez(ar(BX['cb']), al(BX['c']), mix(PAL['C'][0]), width=6)
bez(ar(BX['cb']), al(BX['d']), mix(PAL['D'][0]), width=6)
for main_b, subs, key in [(BX['a'], BX['a_subs'], 'A'), (BX['b'], BX['b_subs'], 'B')]:
    for b, _ in subs:
        bez(al(main_b), ar(b), mix(PAL[key][0]), width=2)
for b, kind in BX['e_subs']:
    if kind == 'group':
        bez(al(BX['e']), ar(b), mix(PAL['E'][0]), width=3)
prev_group = None
for b, kind in BX['e_subs']:
    if kind == 'group':
        prev_group = b
    elif prev_group is not None:
        bez((prev_group[0] + 120, prev_group[3]), ar(b), mix(PAL['E'][0]), width=1)
for b in BX['c_subs']:
    bez(al(BX['c']), ar(b), mix(PAL['C'][0]), width=2)
for b in BX['d_subs']:
    bez(al(BX['d']), ar(b), mix(PAL['D'][0]), width=2)

# ===== 第二遍：真画布上绘制节点（盖在连线上层） =====
DD = DREAL
BX2 = layout()
assert BX2['yb'] == BX['yb']

# ===== 标题 + 图例 =====
DREAL.text((60, 44), '「川香小馆」智慧点餐系统 · 项目全景思维导图',
           font=F(62, True), fill=(60, 40, 36))
DREAL.text((60, 132), '每个分支 = 一个部件；每个灰色小字 = 它干什么 / 利用了什么原理（人话版）',
           font=F(30), fill=(140, 120, 110))

ly = BX2['yb'] + 80
DREAL.rounded_rectangle([100, ly, 5560, ly + 330], 22, fill=(255, 255, 255),
                        outline=(220, 210, 200), width=3)
DREAL.text((140, ly + 30), '一句话读图：', font=F(34, True), fill=(60, 40, 36))
DREAL.text((140, ly + 100), '顾客在小程序点单付钱 → 后端校验规则、锁库存、写账本 → WebSocket 一秒弹到商户大屏 → 接单叫号 → 评价 → 数据进报表。',
           font=F(30), fill=(80, 70, 64))
DREAL.text((140, ly + 170), '收尾金句：一条订单从手机到后端到数据库再实时弹回商户大屏，每一环都有实现、有测试、有演示。',
           font=F(30), fill=(80, 70, 64))
DREAL.text((140, ly + 240), '技术选型全部对着具体问题来：防超卖防的是并发抢购，防注入防的是恶意输入，心跳重连保的是现场网络抖动——没有一个是为了炫技。',
           font=F(30), fill=(80, 70, 64))

img.save(r'D:\work\chuanxiang-v3\docs\项目思维导图.png')
print('saved', img.size, 'bottom=', ly + 330)
