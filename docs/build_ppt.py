# -*- coding: utf-8 -*-
# 川香小馆项目介绍 PPT 生成脚本（16:9，10 页）
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

RED = RGBColor(0xC0, 0x39, 0x2B)
ORANGE = RGBColor(0xE6, 0x7E, 0x22)
DARK = RGBColor(0x2C, 0x3E, 0x50)
GRAY = RGBColor(0x7F, 0x8C, 0x8D)
LIGHT = RGBColor(0xFD, 0xF3, 0xEF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE = RGBColor(0x09, 0x84, 0xE3)
GREEN = RGBColor(0x00, 0xB8, 0x94)
FONT = '微软雅黑'

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def set_font(run, size, color=DARK, bold=False):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.color.rgb = color
    f.bold = bold
    # 东亚字体
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', FONT)

def box(slide, x, y, w, h, fill=None, line=None, radius=True):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1.2)
    shp.shadow.inherit = False
    return shp

def text(slide, x, y, w, h, content, size, color=DARK, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if isinstance(ln, tuple):   # (text, color, bold, size_override)
            t, c, b = ln[0], ln[1], ln[2]
            sz = ln[3] if len(ln) > 3 else size
            set_font(p.add_run(), 1, c, b)  # placeholder, replaced below
            p.runs[0].text = t
            set_font(p.runs[0], sz, c, b)
        else:
            r = p.add_run()
            r.text = ln
            set_font(r, size, color, bold)
    return tb

def header(slide, title, subtitle=None):
    box(slide, 0.55, 0.42, 0.14, 0.62, fill=RED, radius=False)
    text(slide, 0.85, 0.38, 10.5, 0.7, title, 30, DARK, True)
    if subtitle:
        text(slide, 0.85, 1.02, 11.8, 0.4, subtitle, 13, GRAY)

def chip(slide, x, y, w, h, title, body, tcolor=RED):
    box(slide, x, y, w, h, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
    text(slide, x + 0.25, y + 0.18, w - 0.5, 0.5, title, 16, tcolor, True)
    text(slide, x + 0.25, y + 0.72, w - 0.5, h - 0.9, body, 12.5, DARK)

# ============ 1. 封面 ============
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=LIGHT, radius=False)
box(s, 0, 2.55, 13.333, 2.4, fill=RED, radius=False)
text(s, 1.2, 3.0, 10.9, 1.0, '川香小馆 · 智慧点餐系统', 44, WHITE, True, PP_ALIGN.CENTER)
text(s, 1.2, 4.1, 10.9, 0.6, '微信小程序 + Web 商户端 + Node.js/MySQL 全栈实战',
     18, RGBColor(0xFF, 0xE0, 0xD6), False, PP_ALIGN.CENTER)
text(s, 1.2, 1.5, 10.9, 0.6, '软件应用与小程序开发 · 项目作品', 18, GRAY, False, PP_ALIGN.CENTER)

# ============ 2. 背景与痛点 ============
s = prs.slides.add_slide(BLANK)
header(s, '项目背景：餐饮门店的四个真实痛点')
items = [
    ('高峰排长队', '午间高峰窗口拥堵，\n排队平均 10 分钟以上，\n体验差、流失高'),
    ('纸质单易出错', '手写订单易漏单、\n算错账，纠纷无凭据，\n商户对账全靠回忆'),
    ('库存靠拍脑袋', '备多少全凭经验，\n卖超了尴尬、备多了浪费，\n售罄信息顾客不知道'),
    ('经营无数据', '卖什么好、今天赚多少，\n没有统计没有排行，\n经营决策两眼一抹黑'),
]
for i, (t, b) in enumerate(items):
    x = 0.75 + i * 3.05
    box(s, x, 1.75, 2.85, 3.6, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
    num = box(s, x + 1.05, 2.05, 0.75, 0.75, fill=RED)
    text(s, x + 1.05, 2.13, 0.75, 0.6, str(i + 1), 26, WHITE, True, PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.0, 2.45, 0.5, t, 17, DARK, True, PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.55, 2.45, 1.7, b.split('\n'), 12, GRAY, False, PP_ALIGN.CENTER)
text(s, 0.75, 5.75, 11.8, 0.8, '「川香小馆」用一套线上点餐系统，把这四个问题一次解决。',
     18, RED, True, PP_ALIGN.CENTER)

# ============ 3. 系统架构 ============
s = prs.slides.add_slide(BLANK)
header(s, '系统架构：前后端分离 + 实时通道', '三层架构 · Node.js + Express + MySQL(InnoDB) · WebSocket 与 REST API 共享 3100 端口')
# 前端层
box(s, 0.75, 1.75, 3.5, 4.3, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
text(s, 1.0, 2.0, 3.0, 0.4, '前端层', 17, BLUE, True)
text(s, 1.0, 2.55, 3.0, 3.3,
     ['📱 微信小程序（顾客端）', '　菜单 / 购物车 / 下单', '　取餐号 / 订单跟踪 / 评价',
      '', '💻 Web 商户端（浏览器）', '　实时接单 / 叫号大屏', '　库存管理 / 经营统计'],
     13, DARK)
# 后端层
box(s, 4.9, 1.75, 3.5, 4.3, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
text(s, 5.15, 2.0, 3.0, 0.4, '服务层 Express', 17, RED, True)
text(s, 5.15, 2.55, 3.0, 3.4,
     ['REST API（JWT 鉴权）', '下单事务 / 库存扣减', '状态机（接单→完成）',
      '取餐号 / 评价 / 统计', 'WebSocket 推送中心', '　新单 / 叫号 / 好评广播', '　商户通道鉴权隔离'],
     13, DARK)
# 数据层
box(s, 9.05, 1.75, 3.5, 4.3, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
text(s, 9.3, 2.0, 3.0, 0.4, '数据层 MySQL', 17, GREEN, True)
text(s, 9.3, 2.55, 3.0, 3.3,
     ['users（scrypt 密码哈希）', 'dishes（菜品/规格/库存）', 'orders / order_items',
      'reviews（评价唯一约束）', '事务 + 行级锁', 'SELECT ... FOR UPDATE'],
     13, DARK)
for x0, x1 in ((4.25, 4.9), (8.4, 9.05)):
    ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x0), Inches(3.7), Inches(0.65), Inches(0.4))
    ar.fill.solid(); ar.fill.fore_color.rgb = ORANGE; ar.line.fill.background(); ar.shadow.inherit = False
text(s, 0.75, 6.35, 11.8, 0.5, '小程序 / 商户端同源接口、同一套数据库——一处改价格，两端即时生效',
     13, GRAY, False, PP_ALIGN.CENTER)

# ============ 4. 功能总览 ============
def pill_panel(s, x, y, w, title, icon, color, items, ih=0.46, gap=0.10, fs=12):
    """标题色条 + emoji 徽章药丸列表"""
    bar = box(s, x, y, w, 0.55, fill=color)
    text(s, x + 0.25, y + 0.10, w - 0.5, 0.4, f'{icon} {title}', 15, WHITE, True)
    yy = y + 0.72
    for it in items:
        box(s, x, yy, w, ih, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
        text(s, x + 0.12, yy, 0.5, ih, it[0], 13, color, True, PP_ALIGN.CENTER)
        text(s, x + 0.62, yy + 0.03, w - 0.75, ih - 0.06, it[1:], fs, DARK)
        yy += ih + gap

s = prs.slides.add_slide(BLANK)
header(s, '功能总览：两个端，全闭环')
pill_panel(s, 0.75, 1.7, 5.75, '顾客端（微信小程序）', '📱', BLUE, [
    '🍜 菜单浏览：图片、规格（辣度/加香菜）、实时售罄',
    '🔍 搜索直达：输入「肉片」秒出 2 道菜，注入串免疫',
    '🛒 购物车：加减规格合并、库存实时截断',
    '💳 模拟支付：下单→支付→出餐号，超时未付自动关单',
    '🎫 取餐号 A007：支付成功即出号，订单页大字展示',
    '📋 订单跟踪：待支付→已接单→已完成 三态可视',
    '↩️ 误点取消：未付关单 / 已付退款，库存自动返还',
    '⭐ 订单评价：1~5 星 + 一句话评语，一单一评'])
pill_panel(s, 6.85, 1.7, 5.75, '商户端（Web 后台）', '💻', RED, [
    '📡 实时接单：WebSocket 毫秒级弹新单 + 提示音',
    '📢 叫号大屏：一键全屏弹出「请 A013 取餐」',
    '📦 库存管理：补货 +N / 精确设定 / 售罄自动置灰',
    '➕ 自助加菜：表单上架新菜，顾客端刷新即见',
    '📊 经营统计：今日营收 / 评分口碑 / 7 日趋势图',
    '🔥 热销推荐：按销量聚合 Top4，驱动顾客决策'])

# ============ 5. 亮点① 交易安全与并发 ============
s = prs.slides.add_slide(BLANK)
header(s, '技术亮点 ①：交易安全与并发控制', '两个人同时抢最后一份怎么办？——用数据回答')
text(s, 0.75, 1.6, 6.0, 4.3, [
    ('总价后端重算', RED, True, 15),
    '前端传的金额只是展示，落库金额一律按数据库价格重算，杜绝 1 分钱订单',
    ('事务 + 行级锁', RED, True, 15),
    '下单 = 插订单 + 插明细 + 扣库存，包在同一个事务里；',
    'SELECT ... FOR UPDATE 锁菜品行，再 WHERE stock >= count 条件扣减',
    ('失败即回滚', RED, True, 15),
    '任何一步失败整体回滚，库存永远不为负，订单不出现半截数据',
], 12.5, DARK, line_spacing=1.3)
box(s, 7.1, 1.6, 5.5, 4.7, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
text(s, 7.35, 1.8, 5.0, 0.5, '并发压测实测（本机，20 并发抢购）', 15, DARK, True)
rows = [('场景', '成功', '拒绝(409)', '结果'),
        ('库存99 · 20人买1', '20', '0', '99→79 ✓'),
        ('库存 5，20 人抢', '5', '15', '归 0 零超卖 ✓'),
        ('库存 0，10 人抢', '0', '10', '全部拒绝 ✓')]
tb = s.shapes.add_table(4, 4, Inches(7.35), Inches(2.4), Inches(5.0), Inches(2.4)).table
tb.columns[0].width = Inches(1.7); tb.columns[1].width = Inches(0.85)
tb.columns[2].width = Inches(1.0); tb.columns[3].width = Inches(1.45)
for ri, row in enumerate(rows):
    for ci, cell in enumerate(row):
        c = tb.cell(ri, ci)
        c.text = cell
        pr = c.text_frame.paragraphs[0]
        pr.alignment = PP_ALIGN.CENTER
        set_font(pr.runs[0], 11, WHITE if ri == 0 else DARK, ri == 0)
        c.fill.solid()
        c.fill.fore_color.rgb = RED if ri == 0 else (WHITE if ri % 2 else LIGHT)
text(s, 7.35, 5.0, 5.0, 1.1, '同一秒打满 20 个请求：5 份库存恰好 5 单成功，\n其余 15 单全部 409 拒绝——不多卖一份，不少卖一份。',
     12, RED, True)

# ============ 6. 亮点② WebSocket 实时推送 ============
s = prs.slides.add_slide(BLANK)
header(s, '技术亮点 ②：WebSocket 实时推送', '顾客一下单，商户端大屏毫秒级弹单 —— 比 30 秒轮询快三个数量级')
steps = ['📱 顾客提交订单', '🗄️ 事务落库', '📡 WS 广播', '💻 商户弹单+提示音']
for i, st in enumerate(steps):
    x = 0.75 + i * 3.15
    b = box(s, x, 1.8, 2.7, 0.9, fill=WHITE, line=ORANGE)
    text(s, x, 2.0, 2.7, 0.5, st, 14, DARK, True, PP_ALIGN.CENTER)
    if i < 3:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.72), Inches(2.05), Inches(0.42), Inches(0.4))
        ar.fill.solid(); ar.fill.fore_color.rgb = ORANGE; ar.line.fill.background(); ar.shadow.inherit = False
chip(s, 0.75, 3.1, 3.85, 2.9, '可靠机制',
     ['• 30s 心跳，两轮无 pong 清死链', '• 断线 5s 自动重连', '• 30s 轮询兜底：WS 断了业务不中断'], BLUE)
chip(s, 4.75, 3.1, 3.85, 2.9, '安全设计（实测）',
     ['• 连接需带 JWT，验签通过才授商户通道', '• 匿名连接实测：新单广播静默', '• 订单数据不外泄'], RED)
chip(s, 8.75, 3.1, 3.85, 2.9, '广播事件',
     ['• new_order 新单 / order_update 接单', '• next_call 叫号 / stock_update 补货', '• new_review 好评实时提醒'], GREEN)

# ============ 7. 亮点③ 全链路闭环 ============
s = prs.slides.add_slide(BLANK)
header(s, '技术亮点 ③：点餐 → 取餐 → 评价 全链路闭环')
flow = [('📱 下单', '小程序提交\n选菜加购'),
        ('💳 模拟支付', '出交易号\n未付超时关单'),
        ('🔔 商户接单', '实时弹单\n状态机流转'),
        ('📢 叫号取餐', '全屏大字\n双声提示'),
        ('⭐ 评价沉淀', '1~5 星评语\n营收/评分进统计')]
for i, (t, b) in enumerate(flow):
    x = 0.75 + i * 2.45
    box(s, x, 1.9, 2.15, 2.1, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
    text(s, x, 2.1, 2.15, 0.5, t, 15, RED, True, PP_ALIGN.CENTER)
    text(s, x, 2.65, 2.15, 1.2, b.split('\n'), 11.5, GRAY, False, PP_ALIGN.CENTER)
    if i < 4:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.17), Inches(2.75), Inches(0.26), Inches(0.4))
        ar.fill.solid(); ar.fill.fore_color.rgb = ORANGE; ar.line.fill.background(); ar.shadow.inherit = False
text(s, 0.75, 4.4, 11.8, 0.5, '每一环都实时同步：下单 → 支付出号 → 商户弹单 → 叫号大屏 → 评价进统计',
     14, DARK, True, PP_ALIGN.CENTER)
box(s, 0.75, 5.1, 11.85, 1.3, fill=LIGHT, line=ORANGE)
text(s, 1.0, 5.3, 11.3, 0.9, [
    ('演示剧本（2 分钟）', RED, True, 14),
    '手机搜「肉片」下单 → 点模拟支付亮出取餐号 → 大屏弹新单 → 后台接单 → 点叫号全屏弹出 → 完成订单营业额+32 → 现场补货让售罄菜品复活',
], 12, DARK)

# ============ 8. 系统实拍 ============
s = prs.slides.add_slide(BLANK)
header(s, '系统实拍：顾客端 + 商户端真实运行截图')
# 左：PC 顾客端菜单（竖图 860x2400）
s.shapes.add_picture(r'D:\work\chuanxiang-v3\_shots\pc-customer-menu.png',
                     Inches(0.75), Inches(1.55), height=Inches(5.55))
text(s, 0.75, 7.08, 1.9, 0.35, '顾客端菜单界面', 11, GRAY, False, PP_ALIGN.CENTER)
# 右：商户后台全貌（横图 2560x1900）
s.shapes.add_picture(r'D:\work\chuanxiang-v3\_shots\admin-final-top.png',
                     Inches(3.1), Inches(1.55), height=Inches(4.1))
text(s, 3.1, 5.75, 6.2, 0.35, '商户后台：统计卡 · 7 日趋势 · 库存管理', 11, GRAY, False, PP_ALIGN.CENTER)
box(s, 9.75, 1.9, 2.9, 4.4, fill=LIGHT, line=ORANGE)
text(s, 9.95, 2.15, 2.5, 3.9, [
    ('看图说话', RED, True, 14),
    '', '• 左：顾客看到什么就买什么，售罄自动置灰', '',
    '• 右上：营收/评分/趋势实时统计', '',
    '• 右下：每道菜的库存一条横排管理', '',
    ('真机实拍截图，系统现场可完整演示', DARK, True, 12),
], 12, DARK)

# ============ 9. 演示视频（双视频内嵌，现场单击播放） ============
s = prs.slides.add_slide(BLANK)
header(s, '真机演示：双端视频（现场播放）', '左：商户端后台视角 · 右：顾客端小程序视角')
s.shapes.add_movie(r'D:\work\chuanxiang-v3\docs\川香小馆演示视频.mp4',
                   Inches(0.55), Inches(1.62), width=Inches(5.9), height=Inches(4.75),
                   poster_frame_image=r'D:\work\chuanxiang-v3\_shots\vf15.png',
                   mime_type='video/mp4')
s.shapes.add_movie(r'D:\work\chuanxiang-v3\docs\川香小馆-小程序演示.mp4',
                   Inches(6.95), Inches(1.62), width=Inches(2.94), height=Inches(4.75),
                   poster_frame_image=r'D:\work\chuanxiang-v3\_shots\vsub27.png',
                   mime_type='video/mp4')
text(s, 0.55, 6.45, 5.9, 0.35, '▶ 商户端 34 秒：弹单→接单→叫号→营收→补货', 11.5, GRAY, False, PP_ALIGN.CENTER)
text(s, 6.95, 6.45, 2.94, 0.5, '▶ 小程序 38 秒：搜索→下单→支付→取餐号\n（九步字幕同步）', 11.5, GRAY, False, PP_ALIGN.CENTER)
tb = s.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.35))
tf = tb.text_frame
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
r1 = p.add_run(); r1.text = '内嵌画面若卡住 → 单击此链接直接播放商户端视频　｜　'
r1.font.size = Pt(11); r1.font.color.rgb = RED
r1.hyperlink.address = '川香小馆演示视频.mp4'
r2 = p.add_run(); r2.text = '单击此链接播放小程序视频'
r2.font.size = Pt(11); r2.font.color.rgb = RED
r2.hyperlink.address = '川香小馆-小程序演示.mp4'

# ============ 10. 安全设计 ============
s = prs.slides.add_slide(BLANK)
header(s, '安全设计清单：把「网站被黑」挡在门外', '每一项都有真实实现，可以现场验证')
pill_panel(s, 0.75, 1.75, 3.85, '认证与会话', '🔑', RED, [
    '🪪 JWT 签名会话（7 天过期）',
    '🚪 密钥 ≥32 字符，不足拒绝启动',
    '🧂 scrypt + 随机盐存密码',
    '⏱ 恒定时间比较防时序攻击'], ih=0.52)
pill_panel(s, 4.75, 1.75, 3.85, '接口防护', '🛡', ORANGE, [
    '🚦 登录限流：5 次 / 15 分钟',
    '💉 参数化 SQL，杜绝注入',
    '🙅 越权校验：改他人订单 403',
    '📡 WS 商户通道令牌隔离'], ih=0.52)
pill_panel(s, 8.75, 1.75, 3.85, '业务防线', '🔒', GREEN, [
    '🔐 下单/库存事务 + 行级锁',
    '🔢 数量/金额/条目多重上限',
    '⛓ 状态机单向流转，回退 409',
    '🧼 所有动态内容 HTML 转义'], ih=0.52)

# ============ 11. 项目总结 ============
s = prs.slides.add_slide(BLANK)
header(s, '总结与展望')
pill_panel(s, 0.75, 1.7, 5.75, '已实现（全部可现场演示）', '✅', GREEN, [
    '🏗 全栈落地：小程序 + 商户端 + 后端 + 数据库',
    '🧮 事务/行级锁防超卖，20 并发压测零误差',
    '💳 模拟支付闭环：交易号 / 重复支付 409 / 越权 403',
    '📡 WebSocket 实时接单 + 叫号大屏',
    '🎫 取餐号、库存管理、评价闭环、经营统计',
    '🔍 菜品搜索（注入免疫）+ 误点取消 + 商户加菜'])
pill_panel(s, 6.85, 1.7, 5.75, '展望（架构已预留）', '🚀', ORANGE, [
    '💰 微信支付：需商户资质，payTxnNo 回调位已留',
    '📨 小程序订阅消息：接单/出餐主动通知',
    '⏰ 订单超时自动取消 + 商户端催单',
    '📈 近 7 天销量窗口推荐、会员积分',
    '🌐 部署 HTTPS + 域名，正式上线小程序'])
text(s, 0.75, 6.4, 11.8, 0.6, '一句话：不只是「能点餐」，而是一套安全、实时、可运营的完整业务系统。',
     16, RED, True, PP_ALIGN.CENTER)

# ============ 12. 结尾 ============
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=LIGHT, radius=False)
c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.92), Inches(1.15), Inches(1.5), Inches(1.5))
c.fill.solid(); c.fill.fore_color.rgb = RED; c.line.fill.background(); c.shadow.inherit = False
text(s, 5.92, 1.42, 1.5, 1.0, '川', 48, WHITE, True, PP_ALIGN.CENTER)
text(s, 1.2, 3.0, 10.9, 1.0, '谢谢观看', 40, DARK, True, PP_ALIGN.CENTER)
text(s, 1.2, 4.1, 10.9, 0.6, '欢迎交流 · 完整演示环境已就绪（小程序 + 商户端双端联调）',
     16, GRAY, False, PP_ALIGN.CENTER)
for i, (icon, t) in enumerate((('🍜', '小程序现场演示'), ('📊', '后台实时联动'), ('🎬', '双端视频兜底'))):
    bx = 2.6 + i * 2.85
    box(s, bx, 5.3, 2.55, 0.7, fill=WHITE, line=RGBColor(0xF0, 0xE0, 0xDA))
    text(s, bx + 0.15, 5.38, 0.5, 0.55, icon, 16, RED, True, PP_ALIGN.CENTER)
    text(s, bx + 0.68, 5.44, 1.8, 0.45, t, 12.5, DARK, True)

# ============ 演讲备注（讲稿 + 动作提示，放映按 Alt+F5 查看） ============
NOTES = [
    # P1 封面
    '【20 秒】各位评委老师好。我们参赛的作品是「川香小馆——智慧点餐系统」，一套微信小程序 + Web 商户端 + Node.js/MySQL 的全栈应用。它解决的是餐饮门店里最真实的一件事：高峰期排队、纸质单漏单、库存全靠猜、经营没有数据。下面我从背景、架构、三个技术亮点和演示来汇报。\n\n▶ 动作：微笑环视评委，报出小组号和作品名。',
    # P2 背景
    '【40 秒】我们先调研了餐饮门店的四个痛点：第一，高峰时段排队十分钟以上；第二，手写订单漏单、算错账；第三，备货拍脑袋，卖超了尴尬、备多了浪费，顾客看不到售罄；第四，商户卖什么好、今天赚多少，完全没有数据。这四个痛点对应系统的四条主线：线上点餐、电子订单、实时库存、经营统计。我们的方案不是做一个"能下单的页面"，而是把整条业务流搬上线。\n\n▶ 动作：手指从左到右依次点四个卡片。',
    # P3 架构
    '【40 秒】系统是标准三层架构。前端层：微信小程序顾客端 + Web 商户端，共用同一套接口和数据库——后台改一次价格，两端即时生效。服务层：Node.js + Express，承担 REST API、JWT 鉴权、下单事务和 WebSocket 推送中心，WS 和 REST 共享 3100 端口，一次部署两个通道。数据层：MySQL InnoDB 五张表，关键操作全走事务。\n\n▶ 动作：指图从左讲到右，收尾一句：小程序下单，事务落库，推送广播，商户弹单。',
    # P4 功能总览
    '【40 秒】顾客端八个功能：菜单规格选择、售罄置灰；搜索直达、注入免疫；购物车合并；模拟支付出交易号、超时自动关单；支付成功发取餐号；订单三态跟踪；未付关单/已付退款库存返还；一单一评。商户端六项：WebSocket 毫秒弹单带提示音；一键叫号全屏大字；库存补货设定；自助加菜；经营统计含 7 日趋势；热销 Top4 推荐。两端构成完整闭环。\n\n▶ 动作：不必逐条念，挑搜索、支付、叫号三个亮点讲透，其余一句带过。',
    # P5 并发（最重要）
    '【60 秒·最重要】评委最爱问："两个人同时抢最后一份怎么办？"我们用数据回答。下单三步：插订单、插明细、扣库存，包在同一个事务里；扣库存前 SELECT ... FOR UPDATE 锁菜品行，再 WHERE stock >= 数量条件扣减；前端金额一律后端按数据库价格重算，1 分钱订单进不来。\n\n右边实测：库存 99 → 20 人同秒抢，20 单全成功、99 精确减到 79；库存 5 → 恰好 5 成功 15 个 409，归零零超卖；库存 0 → 全拒绝。\n\n▶ 金句（放慢）：不多卖一份，不少卖一份。\n▶ 备查：FOR UPDATE 只锁被下单的菜品行，压测 20 并发成功请求 22ms 返回。',
    # P6 WebSocket
    '【40 秒】顾客一提交、事务一落库，服务端立即向商户端广播，弹单加提示音毫秒级完成，比 30 秒轮询快三个数量级。可靠性三层：30 秒心跳两轮无 pong 清死链；断线 5 秒自动重连；再兜一层 30 秒轮询，WS 全断了业务也不中断。安全：连接必须带 JWT，验签通过才授商户通道——实测匿名连接对新单广播完全静默，订单数据不外泄。\n\n▶ 备查数字：心跳 30s / 重连 5s / 兜底轮询 30s。',
    # P7 闭环
    '【40 秒】第三个亮点：下单、支付、取餐、评价连成一条实时链路。演示剧本两分钟：手机搜「肉片」下单 → 模拟支付亮出交易号和取餐号 → 大屏弹新订单 → 后台接单 → 叫号全屏弹出 → 完成订单营业额当场 +32 → 现场补货让售罄的菜复活。每一环实时同步，评委可以随时打断随时看。\n\n▶ 动作：此页讲完直接跳 P9 播视频，P8 可按时间取舍。',
    # P8 实拍
    '【20 秒】这一页是系统真实运行截图，不是效果图。左边顾客端菜单，右边商户后台：五张统计卡、近 7 日营收趋势、每道菜的库存管理。答辩现场真机演示，评委看到的和这一页一样。\n\n▶ 若时间紧：一句带过直接翻 P9。',
    # P9 双视频
    '【40 秒】直接播放双端视频。左边商户端 34 秒，右边小程序端 38 秒带九步字幕。请大家注意两端是实时联动的：搜索「肉片」下单 → 支付瞬间商户端毫秒级弹红色新单提醒——这就是 WebSocket，没有轮询刷新 → 接单 → 叫号大屏弹出 → 完成后营收和 7 日趋势当场上涨 → 补货 +10 售罄的麻辣香锅当场复活。\n\n▶ 操作：单击视频画面播放；若画面卡住，点页面底部红色链接用系统播放器打开。播完说：每一步都是系统真实数据，下面逐页拆解实现。',
    # P10 安全
    '【30 秒】安全不是口号，是一张可以现场验证的清单。认证：JWT 签名会话、密钥不足 32 字符服务拒绝启动、scrypt 加盐哈希、恒定时间比较防时序攻击。接口：登录限流 15 分钟 5 次、SQL 全参数化、越权 403、WS 商户通道令牌隔离。业务：事务行级锁、多重上限、状态机单向流转、动态内容 HTML 转义。每一项都实测过。\n\n▶ 动作：三栏从左到右点过去即可，不逐条念。',
    # P11 总结
    '【30 秒】总结：全栈落地、20 并发压测零误差、实时推送、取餐号、库存管理、评价闭环、经营统计，全部可现场演示。展望：微信支付回调位已预留、订阅消息、订单超时自动取消、七日销量推荐、上线 HTTPS。一句话：不只是「能点餐」，而是一套安全、实时、可运营的完整业务系统。\n\n▶ 金句收尾：功能是皮，事务和安全才是骨。',
    # P12 结尾
    '【10 秒】我的汇报到这里，演示环境已经就绪，欢迎评委老师现场提问、现场验证。谢谢！\n\n▶ QA 提示：评委追问高发区——WS vs 轮询 / FOR UPDATE 性能 / 取餐号唯一性 / 刷分防护 / 最大不足（诚实答：单机演示环境、未上 HTTPS 和正式支付，架构已预留）。完整 16 条问答见 docs/答辩讲稿.md。',
]
for slide, note in zip(prs.slides, NOTES):
    slide.notes_slide.notes_text_frame.text = note

prs.save(r'D:\work\chuanxiang-v3\docs\川香小馆项目介绍.pptx')
print('saved')
