#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成模板示例工程的占位素材与示例剧本（程序化绘制，不读取任何外部素材）。

产物（src/common/ 下）：
  icon.png 192×192 RGBA / logo.png 360×180 RGBA / home.png 432×617（标题画）
  img/bg/000.png、001.png 432×514
  img/sp/000.png 432×514 RGBA（半身立绘占位）
  img/cg/000.png、001.png 960×540
  img/t/g0.png 120×68
  assets.js（IMG 索引）/ cglist.js（CGG 分组）
  story/index.txt + story/chunk-000.txt（示例剧本：对白 / 闪白 / 抖动 / CG / 选项 / 两个结局）

用法：python tools/gen_assets.py
依赖：Pillow（pip install pillow）
"""
import io
import json
import os
import random
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMON = os.path.join(ROOT, 'src', 'common')
IMG = os.path.join(COMMON, 'img')
STORY = os.path.join(COMMON, 'story')

FONT_CANDIDATES = [
    'C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/msyh.ttc',
    '/System/Library/Fonts/PingFang.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
]


def ensure(d):
    if not os.path.isdir(d):
        os.makedirs(d)


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def save_png(im, path, colors=64, alpha=False):
    ensure(os.path.dirname(path))
    if alpha:
        q = im.convert('RGBA').quantize(colors=colors, method=Image.FASTOCTREE)
    else:
        q = im.convert('RGB').quantize(colors=colors, method=Image.FASTOCTREE)
    q.save(path, 'PNG', optimize=True)


def vgrad(w, h, top, bottom):
    im = Image.new('RGB', (w, h), top)
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(round(top[i] + (bottom[i] - top[i]) * t)) for i in range(3)))
    return im


def add_stars(im, n, seed):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(im)
    w, h = im.size
    for _ in range(n):
        x = rnd.randint(0, w - 1)
        y = rnd.randint(0, int(h * 0.62))
        r = rnd.choice([1, 1, 1, 2])
        c = rnd.choice([(255, 255, 255), (200, 220, 255), (255, 230, 245)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return im


def glow(im, cx, cy, radius, color, strength=110):
    w, h = im.size
    px = im.load()
    for y in range(max(0, cy - radius), min(h, cy + radius)):
        for x in range(max(0, cx - radius), min(w, cx + radius)):
            dx = x - cx
            dy = y - cy
            d = (dx * dx + dy * dy) ** 0.5
            if d >= radius:
                continue
            a = (1.0 - d / radius) ** 2 * strength / 255.0
            r0, g0, b0 = px[x, y][:3]
            px[x, y] = (int(r0 + (color[0] - r0) * a), int(g0 + (color[1] - g0) * a),
                        int(b0 + (color[2] - b0) * a))
    return im


def text_c(d, xy, s, f, fill):
    try:
        box = d.textbbox((0, 0), s, font=f)
        d.text((xy[0] - (box[2] - box[0]) // 2, xy[1]), s, font=f, fill=fill)
    except Exception:
        d.text(xy, s, font=f, fill=fill)


# ------------------------------------------------------------------ 图片

def make_home():
    """标题画 432×617：夜空渐变 + 星点 + 光晕（下半部分被标题页按钮面板盖住）。"""
    im = vgrad(432, 617, (34, 44, 96), (12, 14, 36))
    add_stars(im, 110, 11)
    glow(im, 330, 150, 120, (255, 214, 236), 90)
    glow(im, 96, 250, 90, (140, 190, 255), 70)
    save_png(im, os.path.join(COMMON, 'home.png'), 64)


def make_logo():
    """标题 LOGO 360×180 透明底：两行字。"""
    w, h = 360, 180
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text_c(d, (w // 2 + 2, 34), 'Gal 模板', font(68), (18, 12, 24, 210))
    text_c(d, (w // 2, 32), 'Gal 模板', font(68), (255, 244, 250, 255))
    d.line([(52, 124), (308, 124)], fill=(255, 216, 230, 190), width=2)
    text_c(d, (w // 2, 134), 'VELA GAL TEMPLATE', font(20), (255, 216, 230, 255))
    save_png(im, os.path.join(COMMON, 'logo.png'), 64, alpha=True)


def make_icon():
    s = 192
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, s - 9, s - 9], radius=42, fill=(32, 22, 38, 255),
                        outline=(185, 80, 121, 255), width=4)
    text_c(d, (s // 2, 34), 'G', font(96), (255, 230, 240, 255))
    save_png(im, os.path.join(COMMON, 'icon.png'), 64, alpha=True)


def make_bgs():
    # 000：夜色（蓝紫）
    im = vgrad(432, 514, (40, 54, 108), (16, 14, 34))
    add_stars(im, 70, 3)
    glow(im, 320, 380, 130, (255, 190, 220), 70)
    d = ImageDraw.Draw(im)
    for i in range(12):
        x = 16 + i * 36
        h = 40 + ((i * 37) % 70)
        d.rectangle([x, 514 - h, x + 26, 514], fill=(12, 12, 26))
    save_png(im, os.path.join(IMG, 'bg', '000.png'), 64)
    # 001：晨光（暖粉橙）
    im = vgrad(432, 514, (255, 206, 170), (92, 74, 120))
    glow(im, 120, 150, 120, (255, 255, 230), 120)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 430, 432, 514], fill=(58, 46, 86))
    save_png(im, os.path.join(IMG, 'bg', '001.png'), 64)


def make_sprite():
    """半身立绘占位 432×514 RGBA：透明底 + 简化人物剪影（头 + 肩 + 身体）。"""
    w, h = 432, 514
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # 身体
    d.rounded_rectangle([96, 300, 336, 560], radius=70, fill=(76, 92, 150, 255))
    # 领口
    d.polygon([(176, 300), (256, 300), (216, 356)], fill=(240, 240, 250, 255))
    # 头
    d.ellipse([146, 116, 286, 286], fill=(255, 226, 214, 255))
    # 头发
    d.pieslice([136, 96, 296, 268], 180, 360, fill=(96, 110, 170, 255))
    d.rectangle([136, 180, 166, 250], fill=(96, 110, 170, 255))
    d.rectangle([266, 180, 296, 250], fill=(96, 110, 170, 255))
    # 眼睛
    d.ellipse([178, 200, 200, 226], fill=(48, 54, 96, 255))
    d.ellipse([232, 200, 254, 226], fill=(48, 54, 96, 255))
    # 腮红
    d.ellipse([164, 232, 186, 244], fill=(255, 180, 190, 200))
    d.ellipse([246, 232, 268, 244], fill=(255, 180, 190, 200))
    save_png(im, os.path.join(IMG, 'sp', '000.png'), 64, alpha=True)


def make_cgs():
    # 000：星港
    im = vgrad(960, 540, (30, 42, 96), (10, 12, 32))
    add_stars(im, 180, 5)
    glow(im, 720, 180, 180, (255, 210, 235), 80)
    d = ImageDraw.Draw(im)
    for i in range(26):
        x = 20 + i * 36
        h = 50 + ((i * 53) % 130)
        d.rectangle([x, 540 - h, x + 28, 540], fill=(8, 10, 24))
    d.text((28, 492), '示例 CG · 星港夜色', font=font(26), fill=(255, 232, 242))
    save_png(im, os.path.join(IMG, 'cg', '000.png'), 48)
    # 001：晨光
    im = vgrad(960, 540, (255, 210, 176), (96, 78, 128))
    glow(im, 280, 180, 170, (255, 255, 236), 110)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 440, 960, 540], fill=(62, 50, 92))
    d.text((28, 492), '示例 CG · 晨光', font=font(26), fill=(255, 246, 236))
    save_png(im, os.path.join(IMG, 'cg', '001.png'), 48)
    # 缩略图
    th = Image.open(os.path.join(IMG, 'cg', '000.png')).convert('RGB').resize((120, 68), Image.LANCZOS)
    save_png(th, os.path.join(IMG, 't', 'g0.png'), 64)


# ------------------------------------------------------------------ 剧本与索引

def make_story():
    """示例剧本（分块格式）。节点字段：
       t:'s' 对白 { n 说话人, x 文本, bg/cg/cs/tint/fx/vo }
       t:'o' 选项 { o:[{x,j}] }   t:'e' 结局 { x }   t:'j' 跳转 { j }
       bg / cg / cs[].i 都是 IMG 下标；fx 为 'flash' / {kind:'shake',...} / 数组；vo 为语音 id
    """
    nodes = [
        {'t': 's', 'n': '', 'x': '这是一段示例对白。', 'bg': 0, 'cg': -1, 'cs': [], 'vo': 'v0'},          # 0
        {'t': 's', 'n': '旁白', 'x': '第二句会闪白。', 'fx': 'flash', 'vo': 'v1'},                          # 1
        {'t': 's', 'n': '主角', 'x': '第三句会抖动，并且带语音。', 'cs': [{'s': 'l', 'i': 3}],
         'fx': {'kind': 'shake', 'axis': 'y', 'amplitude': 4, 'frameMs': 32}, 'vo': 'v2'},              # 2
        {'t': 's', 'n': '主角', 'x': '第四句显示 CG。', 'cg': 2, 'vo': 'v3'},                              # 3
        {'t': 's', 'n': '旁白', 'x': '接下来是一个选项。', 'bg': 1, 'cg': -1, 'cs': [], 'vo': 'v4'},       # 4
        {'t': 'o', 'o': [{'x': '好结局', 'j': 6}, {'x': '坏结局', 'j': 8}]},                               # 5
        {'t': 's', 'n': '旁白', 'x': '这是好结局。'},                                                       # 6
        {'t': 'j', 'j': 10},                                                                              # 7
        {'t': 's', 'n': '旁白', 'x': '这是坏结局。'},                                                       # 8
        {'t': 'j', 'j': 11},                                                                              # 9
        {'t': 'e', 'x': '好结局'},                                                                         # 10
        {'t': 'e', 'x': '坏结局'},                                                                         # 11
    ]
    ensure(STORY)
    with io.open(os.path.join(STORY, 'chunk-000.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(nodes, ensure_ascii=False, separators=(',', ':')))
    idx = {
        'ver': 1,
        'title': 'Gal 模板',
        'nodeCount': len(nodes),
        'chunkSize': 128,
        'entry': 0,
        'trueEnd': 10,
        'chapters': [
            {'id': 'ch1', 'title': '序章', 'start': 0},
            {'id': 'ch2', 'title': '终章', 'start': 4},
        ],
        'chunks': [{'file': '/common/story/chunk-000.txt', 'start': 0, 'count': len(nodes)}],
    }
    with io.open(os.path.join(STORY, 'index.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
    # 清掉可能残留的旧分块
    for fn in os.listdir(STORY):
        if fn.startswith('chunk-') and fn != 'chunk-000.txt':
            os.remove(os.path.join(STORY, fn))


def write_tables():
    img = [
        '/common/img/bg/000.png',
        '/common/img/bg/001.png',
        '/common/img/cg/000.png',
        '/common/img/sp/000.png',
        '/common/img/cg/001.png',
    ]
    with io.open(os.path.join(COMMON, 'assets.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/gen_assets.py 自动生成，请勿手改\n')
        f.write('// 图片索引表：下标即剧本节点里的资源号\n')
        f.write('export const IMG = [\n')
        for p in img:
            f.write('  "%s",\n' % p)
        f.write(']\n')
    with io.open(os.path.join(COMMON, 'cglist.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/gen_assets.py 自动生成，请勿手改\n')
        f.write('// CG 鉴赏分组：n 组名 / th 缩略图 / u 解锁判定用下标 / im 组内 IMG 下标\n')
        f.write('export const CGG = [\n')
        f.write('  { n: "示例 CG", th: "/common/img/t/g0.png", u: 2, im: [2, 4] },\n')
        f.write(']\n')


def main():
    for d in ['', 'img', 'img/bg', 'img/sp', 'img/cg', 'img/t', 'story']:
        ensure(os.path.join(COMMON, d))
    make_home()
    make_logo()
    make_icon()
    make_bgs()
    make_sprite()
    make_cgs()
    make_story()
    write_tables()
    count = 0
    total = 0
    for base, _, files in os.walk(COMMON):
        for fn in files:
            if fn.endswith('.png'):
                count += 1
                total += os.path.getsize(os.path.join(base, fn))
    print('✔ 占位图片完成：%d 张 PNG，共 %.1f KB → src\\common\\img' % (count, total / 1024.0))
    print('✔ 示例剧本完成：12 个节点，1 个分块 → src\\common\\story')


if __name__ == '__main__':
    main()
