#!/usr/bin/env python3
"""红米手表6（432×514）版面自检。

按**元素**而不是按 class 检查（Vela 里 position 可以写在基础类上，
例如 class="sp sp-l"，所以按 class 单看会误报）。

检查项：
  1. manifest.json 的 designWidth == 432（= 物理宽度 → 1 CSS px = 1 物理像素）
  2. 每个页面的 .page 都是 432×514
  3. 模板里每个元素合并后的样式里必须有 position（Vela 硬性要求）
  4. 禁用写法：background 简写 / vw / vh / calc() / 后代选择器
  5. 绝对定位元素不超出屏幕（跳过 overflow:hidden 容器里的内容，那些本来就该被裁）
  6. 贴边元素四角要落在圆角之内：r=96（红米手表6 真机实测：r≈70~100，
     原先按 26 估算偏小，顶角标题 / 按钮在真机上被切）为主，r=112 仅提示
     满宽元素（背景板 / 通栏标题）与居中文字不参与四角判定

用法: python tools/check_layout_w6.py
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uxcss

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES_DIR = os.path.join(ROOT, 'src', 'pages')

W, H = 432, 514
R_W6, R_W5 = 96, 112
TEXT_LH = 1.5

TAG = re.compile(r'<(/?)([a-zA-Z][\w-]*)([^>]*?)(/?)>')


class Node:
    __slots__ = ('tag', 'attrs', 'children', 'parent')

    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = attrs
        self.children = []
        self.parent = parent


def parse_template(src):
    m = re.search(r'<template>([\s\S]*?)</template>', src)
    body = m.group(1) if m else src
    body = re.sub(r'<!--[\s\S]*?-->', '', body)
    root = Node('#root', {}, None)
    cur = root
    for close, tag, attrs, selfclose in TAG.findall(body):
        if close:
            # image / input / slider 没有子节点：开标签不入栈，闭标签也不能弹栈，
            # 否则会把外层容器（如 .viewport / .bgclip）提前弹掉，裁切判定全部失效
            if tag in ('image', 'input', 'slider'):
                continue
            if cur.parent is not None:
                cur = cur.parent
            continue
        node = Node(tag, attrs, cur)
        cur.children.append(node)
        if not selfclose and tag not in ('image', 'input', 'slider'):
            cur = node
    return root


def classes_of(node):
    m = re.search(r'class="([^"]*)"', node.attrs)
    if not m or '{{' in m.group(1):
        return []
    return m.group(1).split()


def merged(rules, node):
    d = {}
    for c in classes_of(node):
        d.update(rules.get(c, {}))
    return d


def inside_round_rect(x, y, r):
    if x < r and y < r:
        return (x - r) ** 2 + (y - r) ** 2 <= r * r
    if x > W - r and y < r:
        return (x - (W - r)) ** 2 + (y - r) ** 2 <= r * r
    if x < r and y > H - r:
        return (x - r) ** 2 + (y - (H - r)) ** 2 <= r * r
    if x > W - r and y > H - r:
        return (x - (W - r)) ** 2 + (y - (H - r)) ** 2 <= r * r
    return True


def walk(node, rules, ox, oy, clipped, out):
    """out 收集 (node, decls, x, y, w, h, clipped)"""
    for ch in node.children:
        d = merged(rules, ch)
        pos = d.get('position')
        x, y, w, h = None, None, None, None
        if pos == 'absolute':
            l = uxcss.px(d.get('left'))
            t = uxcss.px(d.get('top'))
            w = uxcss.px(d.get('width'))
            h = uxcss.px(d.get('height'))
            if h is None:
                lh = uxcss.px(d.get('line-height'))
                fs = uxcss.px(d.get('font-size'))
                h = lh if lh is not None else (round(fs * TEXT_LH, 1) if fs is not None else None)
            if l is not None and t is not None and w is not None and h is not None:
                x, y = ox + l, oy + t
                out.append((ch, d, x, y, w, h, clipped))
        # 子元素的坐标原点：绝对定位元素建立新的包含块
        if pos == 'absolute' and x is not None:
            nx, ny = x, y
        else:
            nx, ny = ox, oy
        walk(ch, rules, nx, ny, clipped or (d.get('overflow') == 'hidden'), out)


def check_page(page):
    path = os.path.join(PAGES_DIR, page, page + '.ux')
    src = io.open(path, encoding='utf-8').read()
    rules = uxcss.parse_style(src)
    root = parse_template(src)
    res = []

    pg = rules.get('page', {})
    if (uxcss.px(pg.get('width')), uxcss.px(pg.get('height'))) != (W, H):
        res.append('CRITICAL .page 不是 %dx%d' % (W, H))

    # --- 每个元素的 position
    def need_pos(n):
        for ch in n.children:
            d = merged(rules, ch)
            if ch.tag in ('#text', 'template') or classes_of(ch) == []:
                need_pos(ch)
                continue
            # 只有用到 top/left/right/bottom 的元素才必须显式写 position；
            # flex 子元素（菜单按钮、list-item 里的卡片）不需要，上游就是这么跑的。
            if 'position' not in d and any(k in d for k in ('top', 'left', 'right', 'bottom')):
                res.append('HIGH <%s class="%s"> 用了定位属性却没写 position'
                           % (ch.tag, ' '.join(classes_of(ch))))
            need_pos(ch)
    need_pos(root)

    # --- 禁用写法
    raw = re.search(r'<style>([\s\S]*?)</style>', src)
    if raw:
        css = uxcss.strip_comments(raw.group(1))
        for pat, msg in [
            (r'(^|[;{\s])background\s*:', 'background 简写（用 background-color）'),
            (r'\dvw|\dvh', 'vw / vh 单位'),
            (r'calc\(', 'calc()'),
            (r'\.\w+\s+\.\w+\s*\{', '后代选择器'),
        ]:
            if re.search(pat, css):
                res.append('HIGH 禁用写法：' + msg)

    # --- 几何
    out = []
    walk(root, rules, 0, 0, False, out)
    for node, d, x, y, w, h, clipped in out:
        name = '.'.join(classes_of(node)) or node.tag
        if not clipped:
            if x < -0.5 or y < -0.5 or x + w > W + 0.5 or y + h > H + 0.5:
                res.append('HIGH %s 超出屏幕 x=%.0f y=%.0f w=%.0f h=%.0f（右下 %.0f,%.0f）'
                           % (name, x, y, w, h, x + w, y + h))
            # 满宽（通栏底板 / 居中标题）不参与四角判定
            full_width = w >= W - 1
            centered = d.get('text-align') == 'center'
            # 立绘 / 机器人 / 通讯头像（sph / spm）是透明底的角色图，位置按构图保持原样，
            # 圆角只会切到透明边，不参与四角判定（真机确认过）。
            cls = classes_of(node)
            if not full_width and not centered and 'sph' not in cls and 'spm' not in cls:
                for label, (cx, cy) in {
                    '左上': (x, y), '右上': (x + w, y),
                    '左下': (x, y + h), '右下': (x + w, y + h),
                }.items():
                    if not inside_round_rect(cx, cy, R_W6):
                        res.append('WARN %s %s角进 r=%d 裁切区（%.0f,%.0f）'
                                   % (name, label, R_W6, cx, cy))
                    elif not inside_round_rect(cx, cy, R_W5):
                        res.append('INFO %s %s角在 r=%d 下会被切（%.0f,%.0f）'
                                   % (name, label, R_W5, cx, cy))
    return res


def main():
    mf = json.load(io.open(os.path.join(ROOT, 'src', 'manifest.json'), encoding='utf-8'))
    dw = mf.get('config', {}).get('designWidth')
    print('manifest designWidth=%r %s' % (dw, '✔' if dw == W else '✖ 应为 %d' % W))

    pages = sorted(p for p in os.listdir(PAGES_DIR)
                   if os.path.isdir(os.path.join(PAGES_DIR, p)))
    allres = []
    for pg in pages:
        r = check_page(pg)
        allres.extend(r)
        hard = [x for x in r if x.startswith(('CRITICAL', 'HIGH'))]
        print('%s %-10s 致命/高 %d  警告 %d'
              % ('✔' if not hard else '✖', pg, len(hard),
                 len([x for x in r if x.startswith('WARN')])))
    print('')
    for line in allres:
        print('  ' + line)
    hard = [x for x in allres if x.startswith(('CRITICAL', 'HIGH'))]
    warn = [x for x in allres if x.startswith('WARN')]
    print('\n合计：致命/高 %d，圆角警告 %d，更圆屏提示 %d'
          % (len(hard), len(warn), len([x for x in allres if x.startswith('INFO')])))
    if hard or warn:
        print('✖ 未通过')
        return 1
    print('✔ 通过：432×514 内、r=96 圆角安全')
    return 0


if __name__ == '__main__':
    sys.exit(main())
