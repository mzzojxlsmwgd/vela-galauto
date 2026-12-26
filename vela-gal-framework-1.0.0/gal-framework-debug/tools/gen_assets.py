#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成调试快应用的全部原创测试图片（不读取、不包含任何 gal 素材）。

产物：
  src/common/home.png icon.png logo.png
  src/common/img/bg/rb_night.png rb_cocoa.png rb_coffee.png       432×514
  src/common/img/stage/flash_stage.png shake_bg.png                352×164
  src/common/img/stage/shake_sp.png                                120×140 RGBA
  src/common/img/cg/cg0.png .. cg8.png                             960×540 16:9
  src/common/img/t/g0.png .. g2.png                                120×68 缩略图

用法：python tools/gen_assets.py
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMON = os.path.join(ROOT, 'src', 'common')
IMG = os.path.join(COMMON, 'img')

FONT_CN = 'C:/Windows/Fonts/msyh.ttc'
FONT_CN_B = 'C:/Windows/Fonts/msyhbd.ttc'
FONT_EN = 'C:/Windows/Fonts/segoeui.ttf'
FONT_EN_B = 'C:/Windows/Fonts/segoeuib.ttf'


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def ensure(path):
    os.makedirs(path, exist_ok=True)


def lerp(a, b, t):
    return int(round(a + (b - a) * t))


def mix(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def vgrad(w, h, stops):
    """竖向渐变：stops = [(0.0, (r,g,b)), (0.5, ...), (1.0, ...)]"""
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                c = mix(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                break
        else:
            c = stops[-1][1]
        d.line([(0, y), (w, y)], fill=c)
    return img


def glow(img, cx, cy, r, color, alpha=140, blur=None):
    """在 RGB 图上叠一团柔光（alpha_composite）"""
    w, h = img.size
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(color[0], color[1], color[2], alpha))
    ov = ov.filter(ImageFilter.GaussianBlur(blur if blur is not None else r * 0.55))
    base = img.convert('RGBA')
    base.alpha_composite(ov)
    return base.convert('RGB')


def save_p8(img, path, colors=48, fast=True):
    ensure(os.path.dirname(path))
    rgb = img.convert('RGB')
    method = Image.Quantize.FASTOCTREE if fast else Image.Quantize.MEDIANCUT
    q = rgb.quantize(colors=colors, method=method, dither=Image.Dither.NONE)
    q.save(path, optimize=True)
    return q


def text_c(d, xy, s, f, fill, anchor='mm', stroke=0, stroke_fill=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


# ------------------------------------------------------------------ 首页 / 图标 / logo

def make_home():
    W, H = 432, 514
    img = vgrad(W, H, [(0.0, (6, 9, 22)), (0.45, (13, 22, 48)), (0.78, (26, 32, 74)), (1.0, (10, 14, 34))])
    img = glow(img, 330, 96, 150, (70, 110, 255), 110)
    img = glow(img, 72, 210, 120, (190, 80, 230), 80)
    img = glow(img, 216, 470, 200, (50, 160, 220), 60)

    # 星点
    rnd = random.Random(20261226)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(140):
        x = rnd.randint(0, W - 1)
        y = rnd.randint(0, int(H * 0.62))
        r = rnd.choice([1, 1, 1, 2])
        a = rnd.randint(70, 220)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(220, 232, 255, a))
    # 行星弧
    d.ellipse([262, 30, 402, 170], outline=(120, 150, 255, 70), width=2)
    d.ellipse([286, 54, 378, 146], fill=(30, 44, 96, 120), outline=(150, 180, 255, 110), width=2)
    d.arc([250, 84, 414, 140], 200, 340, fill=(255, 170, 220, 120), width=3)
    # 透视网格地面
    vx, vy = 216, 352
    for i in range(-8, 9):
        x = 216 + i * 44
        d.line([(vx, vy), (x, H)], fill=(100, 190, 255, 42), width=1)
    yy = 360
    step = 6
    while yy < H:
        d.line([(0, yy), (W, yy)], fill=(100, 190, 255, 34), width=1)
        step = int(step * 1.45)
        yy += step
    # 地平线亮线
    d.line([(0, 352), (W, 352)], fill=(160, 220, 255, 90), width=2)
    img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    save_p8(img, os.path.join(COMMON, 'home.png'), 48, fast=False)


def make_logo():
    W, H = 360, 96
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f1 = font(FONT_CN_B, 42)
    f2 = font(FONT_EN_B, 12)
    # 阴影 + 主标题
    text_c(d, (W // 2 + 2, 42 + 3), '框架调试台', f1, (0, 0, 0, 140))
    text_c(d, (W // 2, 42), '框架调试台', f1, (242, 246, 255, 255))
    # 副标题
    text_c(d, (W // 2, 78), 'V E L A  ·  G A L  F R A M E W O R K', f2, (143, 211, 255, 235))
    # 两侧短线
    d.line([(18, 42), (58, 42)], fill=(255, 158, 196, 200), width=2)
    d.line([(W - 58, 42), (W - 18, 42)], fill=(255, 158, 196, 200), width=2)
    img.save(os.path.join(COMMON, 'logo.png'), optimize=True)


def make_icon():
    S = 192
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    # 圆角渐变底
    grad = vgrad(S, S, [(0.0, (30, 48, 110)), (0.55, (86, 62, 168)), (1.0, (206, 92, 152))])
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([6, 6, S - 6, S - 6], radius=40, fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 16, S - 16, S - 16], radius=32, outline=(255, 255, 255, 46), width=2)
    f = font(FONT_CN_B, 88)
    text_c(d, (S // 2, S // 2 - 8), '框', f, (255, 255, 255, 245))
    f2 = font(FONT_EN_B, 16)
    text_c(d, (S // 2, S - 34), 'GAL FRAMEWORK', f2, (210, 226, 255, 220))
    img.save(os.path.join(COMMON, 'icon.png'), optimize=True)


# ------------------------------------------------------------------ 回退页背景（432×514）

def skyline(d, y_base, color, rnd, w, h, min_h=30, max_h=110, windows=None):
    x = -10
    while x < w:
        bw = rnd.randint(26, 56)
        bh = rnd.randint(min_h, max_h)
        d.rectangle([x, y_base - bh, x + bw, h], fill=color)
        if windows:
            wy = y_base - bh + 8
            while wy < min(h, y_base + 30):
                wx = x + 6
                while wx < x + bw - 6:
                    if rnd.random() < 0.45:
                        d.rectangle([wx, wy, wx + 4, wy + 5], fill=windows)
                    wx += 10
                wy += 12
        x += bw + rnd.randint(2, 10)


def make_rb_bg():
    W, H = 432, 514

    # ---- 夜：开场
    rnd = random.Random(11)
    img = vgrad(W, H, [(0.0, (5, 9, 26)), (0.5, (14, 22, 54)), (0.82, (30, 36, 82)), (1.0, (9, 12, 26))])
    img = glow(img, 330, 120, 120, (120, 150, 255), 90)
    img = glow(img, 80, 420, 150, (255, 170, 90), 70)
    d = ImageDraw.Draw(img)
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(0, 300)
        r = rnd.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(225, 235, 255))
    d.ellipse([316, 78, 372, 134], fill=(245, 238, 210))
    d.ellipse([328, 72, 386, 128], fill=(10, 16, 40))
    skyline(d, 360, (8, 12, 30), rnd, W, H, 36, 120, windows=(255, 214, 140))
    # 桌面灯
    d.ellipse([54, 404, 132, 482], fill=(255, 190, 110))
    img = glow(img, 93, 443, 80, (255, 180, 90), 110)
    d = ImageDraw.Draw(img)
    d.rectangle([88, 450, 98, 514], fill=(22, 18, 30))
    d.polygon([(40, 420), (146, 420), (124, 392), (62, 392)], fill=(255, 214, 150))
    save_p8(img, os.path.join(IMG, 'bg', 'rb_night.png'), 48, fast=False)

    # ---- 暖：热可可线
    rnd = random.Random(12)
    img = vgrad(W, H, [(0.0, (64, 34, 52)), (0.42, (170, 84, 70)), (0.72, (236, 150, 96)), (1.0, (84, 42, 40))])
    img = glow(img, 300, 210, 130, (255, 214, 140), 150)
    img = glow(img, 100, 460, 160, (255, 140, 90), 80)
    d = ImageDraw.Draw(img)
    d.ellipse([262, 172, 338, 248], fill=(255, 236, 190))
    for i, yy in enumerate([300, 322, 346, 372]):
        col = (110 + i * 14, 56 + i * 6, 50 + i * 4)
        d.ellipse([-80, yy, W + 80, yy + 240], fill=col)
    # 杯子
    d.rounded_rectangle([76, 384, 156, 470], radius=14, fill=(246, 232, 214))
    d.ellipse([76, 372, 156, 400], fill=(110, 62, 44))
    d.arc([148, 398, 190, 448], 270, 90, fill=(246, 232, 214), width=9)
    for k in range(3):
        x0 = 96 + k * 20
        d.arc([x0, 322, x0 + 26, 372], 250, 80, fill=(255, 235, 215), width=4)
    save_p8(img, os.path.join(IMG, 'bg', 'rb_cocoa.png'), 48, fast=False)

    # ---- 冷：冰美式线
    rnd = random.Random(13)
    img = vgrad(W, H, [(0.0, (6, 16, 34)), (0.45, (12, 42, 66)), (0.8, (20, 80, 98)), (1.0, (6, 14, 28))])
    img = glow(img, 120, 130, 130, (40, 200, 220), 100)
    img = glow(img, 320, 360, 140, (60, 120, 255), 90)
    d = ImageDraw.Draw(img)
    # 窗格
    for gx in range(0, W, 108):
        d.rectangle([gx, 40, gx + 86, 330], fill=(16, 54, 82), outline=(90, 190, 220), width=2)
        d.line([(gx + 43, 40), (gx + 43, 330)], fill=(90, 190, 220), width=2)
        d.line([(gx, 185), (gx + 86, 185)], fill=(90, 190, 220), width=2)
    # 雨丝
    for _ in range(130):
        x = rnd.randint(0, W + 60)
        y = rnd.randint(0, 330)
        ln = rnd.randint(12, 34)
        d.line([(x, y), (x - 8, y + ln)], fill=(150, 220, 255), width=1)
    skyline(d, 400, (5, 16, 30), rnd, W, H, 40, 110, windows=(120, 230, 240))
    # 霓虹招牌
    for (x, y, w, h, c) in [(48, 352, 96, 20, (255, 90, 170)), (286, 336, 70, 18, (90, 240, 230)), (168, 420, 80, 16, (255, 200, 90))]:
        d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=c)
        img = glow(img, x + w // 2, y + h // 2, w // 2 + 6, c, 80)
        d = ImageDraw.Draw(img)
    # 杯子
    d.rounded_rectangle([92, 404, 168, 486], radius=12, fill=(210, 232, 240))
    d.ellipse([92, 394, 168, 420], fill=(52, 30, 22))
    d.rectangle([112, 360, 118, 400], fill=(240, 120, 170))
    d.rectangle([140, 352, 146, 400], fill=(240, 120, 170))
    save_p8(img, os.path.join(IMG, 'bg', 'rb_coffee.png'), 48, fast=False)


# ------------------------------------------------------------------ 舞台小图（352×164）

def make_stage():
    W, H = 352, 164

    # 闪白示例：明亮天空
    img = vgrad(W, H, [(0.0, (64, 136, 214)), (0.55, (132, 196, 238)), (0.82, (255, 214, 170)), (1.0, (255, 168, 120))])
    img = glow(img, 286, 52, 62, (255, 240, 190), 190)
    d = ImageDraw.Draw(img)
    d.ellipse([264, 30, 308, 74], fill=(255, 244, 200))
    # 云
    for (cx, cy, s) in [(80, 58, 1.0), (190, 40, 0.7), (140, 88, 0.55)]:
        for dx, dy, r in [(-28, 6, 20), (0, 0, 28), (30, 6, 20), (8, 12, 22)]:
            d.ellipse([cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s], fill=(255, 250, 244))
    # 山
    d.polygon([(0, 164), (0, 122), (62, 96), (130, 128), (200, 92), (272, 126), (330, 104), (352, 116), (352, 164)], fill=(74, 96, 150))
    d.polygon([(0, 164), (0, 140), (90, 118), (176, 146), (260, 120), (352, 142), (352, 164)], fill=(46, 64, 108))
    save_p8(img, os.path.join(IMG, 'stage', 'flash_stage.png'), 48, fast=True)

    # 抖动示例：对比强烈的色块 + 地平线，位移一眼可见
    img = vgrad(W, H, [(0.0, (30, 18, 64)), (0.5, (120, 44, 112)), (0.8, (244, 130, 88)), (1.0, (40, 24, 52))])
    img = glow(img, 176, 108, 70, (255, 220, 140), 150)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=(255, 158, 196))
    d.rectangle([0, H - 8, W, H], fill=(126, 232, 224))
    d.rectangle([0, 0, 8, H], fill=(255, 158, 196))
    d.rectangle([W - 8, 0, W, H], fill=(126, 232, 224))
    d.ellipse([142, 62, 210, 130], fill=(255, 236, 170))
    d.polygon([(0, 164), (0, 124), (70, 100), (140, 132), (220, 98), (290, 128), (352, 108), (352, 164)], fill=(36, 24, 70))
    for i, x in enumerate(range(20, W, 44)):
        d.rectangle([x, 140 + (i % 2) * 6, x + 20, 150 + (i % 2) * 6], fill=(255, 214, 150) if i % 2 == 0 else (160, 230, 255))
    save_p8(img, os.path.join(IMG, 'stage', 'shake_bg.png'), 48, fast=True)

    # 抖动示例的「立绘」：透明底几何小机器人（2× 绘制再缩小抗锯齿）
    S = 2
    Ws, Hs = 120 * S, 140 * S
    sp = Image.new('RGBA', (Ws, Hs), (0, 0, 0, 0))
    d = ImageDraw.Draw(sp)
    # 身体
    d.rounded_rectangle([28 * S, 58 * S, 92 * S, 128 * S], radius=18 * S, fill=(52, 86, 170, 255))
    d.rounded_rectangle([40 * S, 74 * S, 80 * S, 106 * S], radius=10 * S, fill=(126, 232, 224, 255))
    # 头
    d.ellipse([20 * S, 10 * S, 100 * S, 78 * S], fill=(236, 242, 255, 255))
    d.ellipse([38 * S, 32 * S, 56 * S, 50 * S], fill=(24, 30, 60, 255))
    d.ellipse([64 * S, 32 * S, 82 * S, 50 * S], fill=(24, 30, 60, 255))
    d.arc([44 * S, 44 * S, 76 * S, 66 * S], 20, 160, fill=(24, 30, 60, 255), width=4 * S)
    # 天线
    d.line([(60 * S, 10 * S), (60 * S, 0)], fill=(255, 158, 196, 255), width=4 * S)
    d.ellipse([52 * S, -6 * S + 6 * S, 68 * S, 10 * S + 6 * S], fill=(255, 158, 196, 255))
    # 围巾
    d.rounded_rectangle([26 * S, 62 * S, 94 * S, 74 * S], radius=6 * S, fill=(255, 158, 196, 255))
    sp = sp.resize((120, 140), Image.LANCZOS)
    ensure(os.path.join(IMG, 'stage'))
    sp.save(os.path.join(IMG, 'stage', 'shake_sp.png'), optimize=True)


# ------------------------------------------------------------------ CG（960×540，16:9）

def cg_night(idx, variant):
    W, H = 960, 540
    rnd = random.Random(100 + idx)
    palettes = [
        [(0.0, (6, 10, 32)), (0.45, (18, 28, 76)), (0.78, (50, 44, 112)), (1.0, (10, 12, 34))],
        [(0.0, (8, 8, 30)), (0.4, (34, 24, 84)), (0.72, (96, 56, 130)), (1.0, (18, 14, 44))],
        [(0.0, (4, 14, 36)), (0.5, (10, 40, 82)), (0.8, (24, 80, 118)), (1.0, (8, 16, 38))],
    ]
    img = vgrad(W, H, palettes[variant])
    img = glow(img, 240 + variant * 160, 150, 180, (100, 130, 255), 90)
    img = glow(img, 760 - variant * 120, 360, 220, (220, 90, 190), 70)
    d = ImageDraw.Draw(img)
    for _ in range(190):
        x, y = rnd.randint(0, W), rnd.randint(0, 330)
        r = rnd.choice([1, 1, 2, 2, 3])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(226, 236, 255))
    # 月亮 / 行星
    if variant == 0:
        d.ellipse([690, 70, 830, 210], fill=(248, 240, 214))
        d.ellipse([724, 62, 862, 198], fill=palettes[0][1][1])
        for (cx, cy, r) in [(730, 150, 10), (760, 118, 6), (712, 190, 7)]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(226, 218, 196))
    elif variant == 1:
        d.ellipse([400, 150, 600, 350], fill=(255, 150, 190))
        d.ellipse([380, 130, 580, 330], fill=(120, 70, 170))
        d.arc([330, 200, 680, 320], 190, 350, fill=(255, 214, 160), width=10)
        d.arc([300, 190, 710, 350], 20, 160, fill=(255, 214, 160), width=4)
    else:
        # 流星
        for k in range(3):
            x0, y0 = 180 + k * 110, 60 + k * 26
            d.line([(x0, y0), (x0 + 150, y0 + 64)], fill=(200, 230, 255), width=3)
            d.ellipse([x0 + 140, y0 + 56, x0 + 160, y0 + 76], fill=(255, 255, 255))
    # 远山 / 天际线
    horizon = 360
    d.rectangle([0, horizon, W, H], fill=(8, 12, 32))
    for layer, (col, hh, top) in enumerate([((18, 24, 62), 110, 360), ((10, 14, 40), 150, 390), ((5, 8, 24), 190, 420)]):
        x = -20
        while x < W:
            bw = rnd.randint(40, 96)
            bh = rnd.randint(30, hh)
            d.rectangle([x, top - bh + 40, x + bw, H], fill=col)
            if layer == 2:
                wy = top - bh + 52
                while wy < H - 20:
                    wx = x + 8
                    while wx < x + bw - 8:
                        if rnd.random() < 0.42:
                            c = rnd.choice([(255, 214, 140), (150, 220, 255), (255, 160, 200)])
                            d.rectangle([wx, wy, wx + 6, wy + 8], fill=c)
                        wx += 14
                    wy += 18
            x += bw + rnd.randint(2, 12)
    # 水面倒影
    for k in range(26):
        y = 440 + k * 4
        x0 = rnd.randint(0, W - 120)
        ln = rnd.randint(40, 160)
        d.line([(x0, y), (x0 + ln, y)], fill=(70 + k * 2, 90 + k, 160 + k), width=2)
    # 编号水印
    f_big = font(FONT_EN_B, 120)
    text_c(d, (W - 60, H - 84), '%02d' % (idx + 1), f_big, (255, 255, 255), anchor='rm')
    f_small = font(FONT_EN_B, 20)
    text_c(d, (48, H - 44), 'DEBUG CG  ·  STAR HARBOR  ·  %02d' % (idx + 1), f_small, (220, 232, 255), anchor='lm')
    return img


def cg_afternoon(idx, variant):
    W, H = 960, 540
    rnd = random.Random(200 + idx)
    palettes = [
        [(0.0, (255, 236, 206)), (0.4, (255, 200, 160)), (0.75, (240, 150, 140)), (1.0, (120, 84, 120))],
        [(0.0, (255, 240, 214)), (0.45, (255, 210, 150)), (0.78, (230, 140, 130)), (1.0, (104, 78, 118))],
        [(0.0, (250, 226, 200)), (0.42, (244, 176, 156)), (0.76, (190, 128, 160)), (1.0, (82, 70, 116))],
    ]
    img = vgrad(W, H, palettes[variant])
    img = glow(img, 180 + variant * 120, 150, 190, (255, 246, 210), 150)
    d = ImageDraw.Draw(img)
    # 窗框
    frame = (74, 52, 48)
    d.rectangle([0, 0, 70, H], fill=frame)
    d.rectangle([0, 0, W, 46], fill=frame)
    d.rectangle([W - 60, 0, W, H], fill=frame)
    d.rectangle([0, H - 46, W, H], fill=frame)
    d.rectangle([470, 0, 492, H], fill=frame)
    d.rectangle([0, 250, W, 268], fill=frame)
    # 窗外远景
    d.polygon([(492, 268), (492, 180), (600, 130), (720, 190), (840, 150), (900, 190), (900, 268)], fill=(226, 150, 132))
    # 光束
    for k in range(3):
        x0 = 150 + k * 110
        d.polygon([(x0, 46), (x0 + 70, 46), (x0 + 420 + k * 40, H - 46), (x0 + 300 + k * 40, H - 46)], fill=(255, 244, 214))
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    d = ImageDraw.Draw(img)
    # 窗台
    d.rectangle([0, 430, W, H], fill=(110, 70, 58))
    d.rectangle([0, 430, W, 444], fill=(160, 108, 84))
    # 盆栽
    px, py = 760, 420
    d.rounded_rectangle([px - 42, py - 36, px + 42, py + 30], radius=10, fill=(214, 132, 96))
    for ang, ln, wd in [(-70, 150, 22), (-40, 180, 24), (-10, 140, 20), (-95, 120, 18), (20, 110, 16)]:
        a = math.radians(ang)
        ex, ey = px + math.cos(a) * ln, py - 36 + math.sin(a) * ln
        d.line([(px, py - 36), (ex, ey)], fill=(54, 108, 82), width=wd)
        d.ellipse([ex - 20, ey - 12, ex + 20, ey + 12], fill=(70, 132, 98))
    # 杯子与书
    d.rounded_rectangle([560, 388, 634, 446], radius=10, fill=(250, 244, 234))
    d.arc([624, 400, 660, 436], 270, 90, fill=(250, 244, 234), width=8)
    d.ellipse([560, 380, 634, 400], fill=(120, 76, 56))
    for k in range(3):
        x0 = 584 + k * 16
        d.arc([x0, 342, x0 + 22, 384], 250, 80, fill=(255, 250, 240), width=4)
    d.rectangle([120, 446, 330, 462], fill=(180, 90, 110))
    d.rectangle([136, 430, 314, 446], fill=(90, 120, 170))
    # 编号水印
    f_big = font(FONT_EN_B, 120)
    text_c(d, (W - 76, H - 84), '%02d' % (idx + 1), f_big, (255, 255, 255), anchor='rm')
    f_small = font(FONT_EN_B, 20)
    text_c(d, (92, H - 68), 'DEBUG CG  ·  AFTERNOON WINDOW  ·  %02d' % (idx + 1), f_small, (255, 246, 232), anchor='lm')
    return img


def cg_neon(idx, variant):
    W, H = 960, 540
    rnd = random.Random(300 + idx)
    palettes = [
        [(0.0, (6, 10, 30)), (0.45, (18, 24, 68)), (0.78, (70, 24, 92)), (1.0, (12, 10, 32))],
        [(0.0, (4, 14, 32)), (0.42, (10, 44, 76)), (0.75, (24, 86, 110)), (1.0, (8, 14, 36))],
        [(0.0, (14, 8, 34)), (0.45, (54, 18, 86)), (0.78, (120, 34, 108)), (1.0, (16, 10, 38))],
    ]
    img = vgrad(W, H, palettes[variant])
    img = glow(img, 200 + variant * 120, 200, 190, (255, 70, 170), 110)
    img = glow(img, 700 - variant * 80, 280, 210, (40, 220, 230), 110)
    d = ImageDraw.Draw(img)
    # 楼群
    rnd2 = random.Random(400 + idx)
    x = -10
    layer = 0
    while x < W:
        bw = rnd2.randint(70, 130)
        bh = rnd2.randint(160, 360)
        top = 470 - bh
        col = [(16, 16, 46), (10, 12, 34), (6, 8, 24)][layer % 3]
        d.rectangle([x, top, x + bw, 470], fill=col)
        # 窗
        wy = top + 16
        while wy < 450:
            wx = x + 12
            while wx < x + bw - 12:
                if rnd2.random() < 0.55:
                    c = rnd2.choice([(255, 210, 120), (110, 230, 240), (255, 120, 180), (150, 170, 255)])
                    d.rectangle([wx, wy, wx + 10, wy + 12], fill=c)
                wx += 20
            wy += 26
        x += bw + rnd2.randint(4, 14)
        layer += 1
    # 霓虹招牌
    signs = [(90, 150, 190, 54, (255, 80, 170)), (360, 210, 150, 44, (70, 236, 232)), (650, 130, 210, 50, (255, 190, 80)), (770, 330, 120, 40, (190, 120, 255))]
    for (x, y, w, h, c) in signs:
        d.rounded_rectangle([x, y, x + w, y + h], radius=12, outline=c, width=4)
        img = glow(img, x + w // 2, y + h // 2, w // 2, c, 70)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x, y, x + w, y + h], radius=12, outline=c, width=4)
    # 湿路面
    d.rectangle([0, 470, W, H], fill=(8, 10, 28))
    for k in range(34):
        y = 476 + k * 2
        x0 = rnd.randint(0, W - 200)
        ln = rnd.randint(60, 240)
        c = rnd.choice([(255, 90, 180), (70, 230, 240), (255, 200, 100)])
        d.line([(x0, y), (x0 + ln, y)], fill=c, width=1)
    # 雨
    for _ in range(220):
        x0 = rnd.randint(0, W + 80)
        y0 = rnd.randint(0, H)
        ln = rnd.randint(16, 44)
        d.line([(x0, y0), (x0 - 10, y0 + ln)], fill=(160, 220, 255), width=1)
    # 编号水印
    f_big = font(FONT_EN_B, 120)
    text_c(d, (W - 60, H - 84), '%02d' % (idx + 1), f_big, (255, 255, 255), anchor='rm')
    f_small = font(FONT_EN_B, 20)
    text_c(d, (48, H - 44), 'DEBUG CG  ·  NEON RAIN  ·  %02d' % (idx + 1), f_small, (230, 240, 255), anchor='lm')
    return img


def make_cg():
    ensure(os.path.join(IMG, 'cg'))
    ensure(os.path.join(IMG, 't'))
    builders = [cg_night, cg_afternoon, cg_neon]
    for g in range(3):
        for p in range(3):
            idx = g * 3 + p
            img = builders[g](idx, p)
            save_p8(img, os.path.join(IMG, 'cg', 'cg%d.png' % idx), 48, fast=True)
        # 缩略图：取组内第一张 cover 裁成 120×68
        src = Image.open(os.path.join(IMG, 'cg', 'cg%d.png' % (g * 3))).convert('RGB')
        tw, th = 120, 68
        scale = max(tw / src.width, th / src.height)
        rw, rh = int(src.width * scale + 0.5), int(src.height * scale + 0.5)
        rs = src.resize((rw, rh), Image.LANCZOS)
        x0 = (rw - tw) // 2
        y0 = (rh - th) // 2
        th_img = rs.crop((x0, y0, x0 + tw, y0 + th))
        save_p8(th_img, os.path.join(IMG, 't', 'g%d.png' % g), 48, fast=True)


def main():
    for d in ['', 'img', 'img/bg', 'img/stage', 'img/cg', 'img/t']:
        ensure(os.path.join(COMMON, d))
    make_home()
    make_logo()
    make_icon()
    make_rb_bg()
    make_stage()
    make_cg()
    total = 0
    for base, _, files in os.walk(COMMON):
        for fn in files:
            if fn.endswith('.png'):
                total += os.path.getsize(os.path.join(base, fn))
    print('✔ 测试图片生成完成：%d 个 PNG，共 %.1f KB' % (
        sum(1 for b, _, fs in os.walk(COMMON) for f in fs if f.endswith('.png')), total / 1024.0))


if __name__ == '__main__':
    main()
