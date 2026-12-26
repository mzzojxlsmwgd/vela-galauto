#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「解包后的内容包」导入 Vela Gal 模板工程（海蓝星之梦版界面 + 闪白/抖动/语音）。

内容包目录（--pack）约定
------------------------
  pack/
    meta.json          必填：标题、角色、素材表、剧本（或 story 字段指向单独文件）
    images/...         图片源文件（PNG / JPG / WebP，尺寸不限）
    voice/<id>.*       语音源文件（ogg / wav / mp3 / m4a / flac / opus / aac，文件名 = 语音 id）

meta.json 字段
--------------
{
  "title": "作品名", "start": "n1",
  "bg":     { "room": "images/bg/room.png" },             // 背景键 → 源图（转 432×514）
  "sprites":{ "h": { "name": "主角", "expr": { "normal": "images/sp/h0.png" } } },
  "cg":     { "cg01": "images/cg/cg01.png" },             // CG 键 → 源图（转 960×540）
  "cgGroups": [ { "n": "第一组", "im": ["cg01"] } ],      // 鉴赏分组；th 可省（自动生成缩略图）
  "titleBg": "images/bg/title.png",                       // 可省：标题画（转 432×617）
  "logo":    "images/logo.png",                           // 可省：标题 LOGO（360×180 透明底）
  "icon":    "images/icon.png",                           // 可省：应用图标（192×192）
  "chapters":[ { "title": "序章", "node": "n1" } ],       // 可省：章节表（默认整篇一章）
  "voiceDir": "voice",                                    // 可省，默认 pack/voice
  "voices":  { "n1": "voice/n1.ogg" },                    // 可省：语音 id → 源文件；省略按文件名匹配
  "story":   "story.json",                                // 可省：剧本节点文件；省略时用 "nodes"
  "nodes":   { "n1": { "text": "...", "next": "n2" }, ... }
}

节点字段（与 src/pages/game/game.ux 一致）
  text / vo / mute / who
  bg  背景键（null = 黑屏）
  cg  CG 键（null = 关闭 CG）
  sp  { "l": "h:smile", "r": null }   槽位 l/c/r（432×514 半身立绘）或 b/d/i/j（小图）
  fx  'flash' | { "kind": "shake", "axis": "y", "amplitude": 4, "frameMs": 32 } | 数组
  next  下一个节点；kind:"choice" + options:[{x,g}]；kind:"end" + result

导入后产物（src/common/）
  story/index.txt + story/chunk-*.txt（每块最多 128 节点）
  assets.js（IMG 数组）  cglist.js（CGG 分组）
  img/bg/*.png 432×514   img/sp/*.png（432×514 RGBA）   img/cg/*.png 960×540
  img/t/*.png 120×68
  voice/*.mp3（单声道 22.05kHz 24kbps）  home.png 432×617  logo.png 360×180  icon.png 192

用法
----
  python tools/import_pack.py --pack D:/packs/my_game
  python tools/import_pack.py --pack D:/packs/my_game --dry-run   # 只校验不写入
  python tools/import_pack.py --pack D:/packs/my_game --no-voice  # 跳过语音转码
依赖：Pillow；ffmpeg（转码语音，可用环境变量 FFMPEG 指定）
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception as e:  # pragma: no cover
    raise SystemExit('需要 Pillow：pip install pillow（%s）' % e)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMON = os.path.join(ROOT, 'src', 'common')
IMG = os.path.join(COMMON, 'img')
STORY = os.path.join(COMMON, 'story')

# 与 pages/game/game.ux 的样式保持一致的素材规格
BG_W, BG_H = 432, 514
CG_W, CG_H = 960, 540
TH_W, TH_H = 120, 68
HOME_W, HOME_H = 432, 617
LOGO_W, LOGO_H = 360, 180
ICON = 192
SP_W, SP_H = 432, 514
# 立绘槽位（l/c/r 半身；b/d 机器人；i/j 通讯头像）
SLOT_ORDER = ['l', 'c', 'r', 'b', 'd', 'i', 'j']
CHUNK_SIZE = 128

DEFAULT_FFMPEG = 'C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'
AUDIO_EXTS = ('.ogg', '.wav', '.mp3', '.m4a', '.flac', '.opus', '.aac')
FONT_CANDIDATES = [
    'C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/msyhbd.ttc',
    '/System/Library/Fonts/PingFang.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
]


def fail(msg):
    print('\n✖ ' + msg, file=sys.stderr)
    sys.exit(1)


def warn(msg):
    print('  ⚠ ' + msg)


def load_json(path):
    with io.open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def cover(im, w, h):
    k = max(w / float(im.width), h / float(im.height))
    im = im.resize((max(1, int(round(im.width * k))), max(1, int(round(im.height * k)))), Image.LANCZOS)
    l = (im.width - w) // 2
    t = (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))


def contain(im, w, h):
    k = min(w / float(im.width), h / float(im.height))
    return im.resize((max(1, int(round(im.width * k))), max(1, int(round(im.height * k)))), Image.LANCZOS)


def save_png(im, path, colors=64, alpha=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if alpha:
        im = im.convert('RGBA')
        q = im.quantize(colors=colors, method=Image.FASTOCTREE)
    else:
        q = im.convert('RGB').quantize(colors=colors, method=Image.FASTOCTREE)
    q.save(path, 'PNG', optimize=True)


def open_rgb(path):
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (0, 0, 0, 255))
        im = Image.alpha_composite(bg, im)
    return im.convert('RGB')


def gradient(w, h, top, bottom):
    im = Image.new('RGB', (w, h), top)
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(round(top[i] + (bottom[i] - top[i]) * t)) for i in range(3)))
    return im


def text_c(d, xy, s, f, fill):
    try:
        box = d.textbbox((0, 0), s, font=f)
        d.text((xy[0] - (box[2] - box[0]) // 2, xy[1]), s, font=f, fill=fill)
    except Exception:
        d.text(xy, s, font=f, fill=fill)


# ------------------------------------------------------------------ 校验

def voice_id_of(key, node):
    if node.get('kind') in ('choice', 'end'):
        return ''
    if not node.get('text') or node.get('mute'):
        return ''
    if 'vo' in node:
        return node.get('vo') or ''
    return key


def validate(meta, nodes, pack_dir):
    errs = []
    warns = []
    start = meta.get('start') or (next(iter(nodes)) if nodes else '')
    if not nodes:
        errs.append('没有剧本节点（meta.nodes 或 meta.story 为空）')
        return start, errs, warns
    if start not in nodes:
        errs.append('start=%r 不在 nodes 里' % start)
    bg = meta.get('bg') or {}
    cg = meta.get('cg') or {}
    sprites = meta.get('sprites') or {}
    cg_groups = meta.get('cgGroups') or []

    for key, n in nodes.items():
        if not isinstance(n, dict):
            errs.append('节点 %s 不是对象' % key)
            continue
        kind = n.get('kind')
        if kind == 'choice':
            opts = n.get('options') or []
            if not opts:
                errs.append('选项节点 %s 没有 options' % key)
            for i, o in enumerate(opts):
                g = o.get('g') if isinstance(o, dict) else None
                if not g or g not in nodes:
                    errs.append('节点 %s 的选项[%d] 目标 %r 不存在' % (key, i, g))
                if not (isinstance(o, dict) and o.get('x')):
                    errs.append('节点 %s 的选项[%d] 缺少文字 x' % (key, i))
        elif kind == 'end':
            pass
        else:
            if 'next' in n and n['next'] and n['next'] not in nodes:
                errs.append('节点 %s 的 next=%r 不存在' % (key, n['next']))
            if n.get('text') is None:
                warns.append('节点 %s 没有 text（会被当成空台词）' % key)
        if n.get('bg') is not None and n['bg'] not in bg:
            errs.append('节点 %s 引用了不存在的背景 %r' % (key, n['bg']))
        if n.get('cg') is not None and n['cg'] not in cg:
            errs.append('节点 %s 引用了不存在的 CG %r' % (key, n['cg']))
        sp = n.get('sp')
        if isinstance(sp, dict):
            for slot in sp:
                if slot not in SLOT_ORDER:
                    errs.append('节点 %s 的立绘槽位 %r 不认识（可用 %s）' % (key, slot, '/'.join(SLOT_ORDER)))
                    continue
                code = sp.get(slot)
                if not code:
                    continue
                parts = str(code).split(':')
                sdef = sprites.get(parts[0])
                expr = parts[1] if len(parts) > 1 else 'normal'
                if not sdef or expr not in (sdef.get('expr') or {}):
                    errs.append('节点 %s 引用了不存在的立绘 %r' % (key, code))
        fx = n.get('fx')
        for item in (fx if isinstance(fx, list) else ([fx] if fx else [])):
            k = item if isinstance(item, str) else (item.get('kind') if isinstance(item, dict) else None)
            if k not in ('flash', 'shake'):
                errs.append('节点 %s 的 fx=%r 不认识（只支持 flash / shake）' % (key, item))

    def chk(p, what):
        if p and not os.path.exists(os.path.join(pack_dir, p)):
            errs.append('%s 源文件不存在：%s' % (what, p))

    for k, p in bg.items():
        chk(p, '背景 %s' % k)
    for k, p in cg.items():
        chk(p, 'CG %s' % k)
    for k, sdef in sprites.items():
        for ex, p in (sdef.get('expr') or {}).items():
            chk(p, '立绘 %s:%s' % (k, ex))
    for g in cg_groups:
        for k in g.get('im') or []:
            if k not in cg:
                errs.append('CG 分组 %r 引用了不存在的 CG %r' % (g.get('n'), k))
        chk(g.get('th'), '分组 %r 的缩略图' % g.get('n'))
    chk(meta.get('titleBg'), 'titleBg')
    chk(meta.get('logo'), 'logo')
    chk(meta.get('icon'), 'icon')
    for c in (meta.get('chapters') or []):
        if c.get('node') not in nodes:
            errs.append('章节 %r 的起始节点 %r 不存在' % (c.get('title'), c.get('node')))

    seen = set()
    stack = [start]
    while stack:
        k = stack.pop()
        if k in seen or k not in nodes:
            continue
        seen.add(k)
        n = nodes[k]
        if n.get('kind') == 'choice':
            stack.extend([o.get('g') for o in (n.get('options') or []) if isinstance(o, dict)])
        elif n.get('next'):
            stack.append(n['next'])
    unreachable = [k for k in nodes if k not in seen]
    if unreachable:
        warns.append('%d 个节点不可达：%s' % (len(unreachable), ', '.join(unreachable[:8]) + ('…' if len(unreachable) > 8 else '')))
    return start, errs, warns


# ------------------------------------------------------------------ 图片

def import_images(meta, pack_dir, title):
    img = []
    bg_idx = {}
    sp_idx = {}
    cg_idx = {}

    def add(url):
        img.append(url)
        return len(img) - 1

    for key, rel in (meta.get('bg') or {}).items():
        im = cover(open_rgb(os.path.join(pack_dir, rel)), BG_W, BG_H)
        fname = 'bg_%s.png' % key
        save_png(im, os.path.join(IMG, 'bg', fname), 64)
        bg_idx[key] = add('/common/img/bg/' + fname)

    for key, sdef in (meta.get('sprites') or {}).items():
        exprs = {}
        for ex, rel in (sdef.get('expr') or {}).items():
            im = Image.open(os.path.join(pack_dir, rel)).convert('RGBA')
            im2 = contain(im, SP_W, SP_H)
            canvas = Image.new('RGBA', (SP_W, SP_H), (0, 0, 0, 0))
            canvas.alpha_composite(im2, ((SP_W - im2.width) // 2, SP_H - im2.height))
            fname = 'sp_%s_%s.png' % (key, ex)
            save_png(canvas, os.path.join(IMG, 'sp', fname), 64, alpha=True)
            exprs[ex] = add('/common/img/sp/' + fname)
        sp_idx[key] = exprs

    for key, rel in (meta.get('cg') or {}).items():
        im = cover(open_rgb(os.path.join(pack_dir, rel)), CG_W, CG_H)
        fname = 'cg_%s.png' % key
        save_png(im, os.path.join(IMG, 'cg', fname), 48)
        cg_idx[key] = add('/common/img/cg/' + fname)
        save_png(im.resize((TH_W, TH_H), Image.LANCZOS), os.path.join(IMG, 't', 'th_%s.png' % key), 64)

    groups = []
    for i, g in enumerate(meta.get('cgGroups') or []):
        ims = [k for k in (g.get('im') or []) if k in cg_idx]
        if not ims:
            continue
        if g.get('th'):
            th = cover(open_rgb(os.path.join(pack_dir, g['th'])), TH_W, TH_H)
            save_png(th, os.path.join(IMG, 't', 'g%d.png' % i), 64)
            th_url = '/common/img/t/g%d.png' % i
        else:
            th_url = '/common/img/t/th_%s.png' % ims[0]
        groups.append({'n': g.get('n') or ('分组 %d' % (i + 1)), 'th': th_url, 'u': cg_idx[ims[0]],
                       'im': [cg_idx[k] for k in ims]})

    if meta.get('titleBg'):
        tb = cover(open_rgb(os.path.join(pack_dir, meta['titleBg'])), HOME_W, HOME_H)
    else:
        tb = gradient(HOME_W, HOME_H, (34, 44, 96), (12, 14, 36))
    save_png(tb, os.path.join(COMMON, 'home.png'), 64)

    if meta.get('logo'):
        lg = contain(Image.open(os.path.join(pack_dir, meta['logo'])).convert('RGBA'), LOGO_W, LOGO_H)
        canvas = Image.new('RGBA', (LOGO_W, LOGO_H), (0, 0, 0, 0))
        canvas.alpha_composite(lg, ((LOGO_W - lg.width) // 2, (LOGO_H - lg.height) // 2))
        save_png(canvas, os.path.join(COMMON, 'logo.png'), 64, alpha=True)
    else:
        lg = Image.new('RGBA', (LOGO_W, LOGO_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lg)
        text_c(d, (LOGO_W // 2, 34), title, font(48), (255, 244, 250, 255))
        save_png(lg, os.path.join(COMMON, 'logo.png'), 64, alpha=True)

    if meta.get('icon'):
        ic = contain(Image.open(os.path.join(pack_dir, meta['icon'])).convert('RGBA'), ICON, ICON)
        canvas = Image.new('RGBA', (ICON, ICON), (0, 0, 0, 0))
        canvas.alpha_composite(ic, ((ICON - ic.width) // 2, (ICON - ic.height) // 2))
        save_png(canvas, os.path.join(COMMON, 'icon.png'), 64, alpha=True)
    else:
        ic = Image.new('RGBA', (ICON, ICON), (0, 0, 0, 0))
        d = ImageDraw.Draw(ic)
        d.rounded_rectangle([8, 8, ICON - 9, ICON - 9], radius=40, fill=(32, 22, 38, 255))
        ch = (title or 'G').strip()[:1] or 'G'
        text_c(d, (ICON // 2, 46), ch, font(84), (255, 255, 255, 255))
        save_png(ic, os.path.join(COMMON, 'icon.png'), 64, alpha=True)

    return img, bg_idx, sp_idx, cg_idx, groups


# ------------------------------------------------------------------ 语音

def find_ffmpeg():
    env = os.environ.get('FFMPEG')
    if env and os.path.exists(env):
        return env
    w = shutil.which('ffmpeg')
    if w:
        return w
    if os.path.exists(DEFAULT_FFMPEG):
        return DEFAULT_FFMPEG
    return None


def resolve_voice_sources(meta, pack_dir, ids):
    voice_dir = os.path.join(pack_dir, meta.get('voiceDir') or 'voice')
    explicit = meta.get('voices') or {}
    out = {}
    for vid in ids:
        if vid in explicit:
            p = os.path.join(pack_dir, explicit[vid])
            if os.path.exists(p):
                out[vid] = p
            continue
        for ext in AUDIO_EXTS:
            p = os.path.join(voice_dir, vid + ext)
            if os.path.exists(p):
                out[vid] = p
                break
    return out


def import_voice(meta, pack_dir, ids, no_voice):
    vdir = os.path.join(COMMON, 'voice')
    os.makedirs(vdir, exist_ok=True)
    sources = resolve_voice_sources(meta, pack_dir, ids)
    missing = [i for i in ids if i not in sources]
    if no_voice:
        return missing, 'skipped'

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return ids, 'no-ffmpeg'

    for vid, src in sources.items():
        dst = os.path.join(vdir, vid + '.mp3')
        cmd = [ffmpeg, '-y', '-loglevel', 'error', '-i', src, '-ac', '1', '-ar', '22050', '-b:a', '24k', dst]
        subprocess.run(cmd, check=True)

    valid = set(vid + '.mp3' for vid in sources)
    for fn in os.listdir(vdir):
        if fn.endswith('.mp3') and fn not in valid:
            os.remove(os.path.join(vdir, fn))
    return missing, 'ok'


# ------------------------------------------------------------------ 剧本编译（内容包节点 → 分块节点流）

def compile_story(meta, start, nodes, bg_idx, sp_idx, cg_idx):
    keys = list(nodes.keys())
    # 先算每个节点在输出流里的起始下标：说话节点可能额外插一条 {t:'j'} / {t:'e'}，
    # 所以下标不能直接用 keys 的顺序号，必须按实际输出条数累计。
    pc_of = {}
    cur = 0
    for i, key in enumerate(keys):
        pc_of[key] = cur
        n = nodes[key]
        if n.get('kind') in ('choice', 'end'):
            cur += 1
            continue
        nxt = n.get('next')
        extra = 0
        if nxt:
            if nxt not in nodes:
                extra = 1  # 悬空 next：当成结局
            elif i + 1 >= len(keys) or keys[i + 1] != nxt:
                extra = 1  # 目标不是紧邻的下一个节点，需要显式跳转
        else:
            extra = 1      # 没有 next：直接收束成结局
        cur += 1 + extra

    out = []
    cur_sp = {}

    for key in keys:
        n = nodes[key]
        kind = n.get('kind')
        if kind == 'choice':
            opts = []
            for o in (n.get('options') or []):
                opts.append({'x': o.get('x') or '', 'j': pc_of[o.get('g')]})
            out.append({'t': 'o', 'o': opts})
            continue
        if kind == 'end':
            out.append({'t': 'e', 'x': n.get('result') or '— 完 —'})
            continue

        node = {'t': 's', 'n': n.get('who') or '', 'x': n.get('text') or ''}
        if 'bg' in n:
            node['bg'] = bg_idx[n['bg']] if n.get('bg') else -1
        if 'cg' in n:
            node['cg'] = cg_idx[n['cg']] if n.get('cg') else -1
        if 'sp' in n and isinstance(n.get('sp'), dict):
            for slot, code in n['sp'].items():
                if not code:
                    cur_sp.pop(slot, None)
                else:
                    parts = str(code).split(':')
                    ex = parts[1] if len(parts) > 1 else 'normal'
                    cur_sp[slot] = sp_idx[parts[0]][ex]
            node['cs'] = [{'s': s, 'i': cur_sp[s]} for s in SLOT_ORDER if s in cur_sp]
        if n.get('fx'):
            node['fx'] = n['fx']
        vid = voice_id_of(key, n)
        if vid:
            node['vo'] = vid
        out.append(node)

        nxt = n.get('next')
        if nxt and nxt in pc_of:
            if pc_of[nxt] != len(out):
                out.append({'t': 'j', 'j': pc_of[nxt]})
        else:
            out.append({'t': 'e', 'x': n.get('result') or '— 完 —'})

    chunks = []
    for i in range(0, len(out), CHUNK_SIZE):
        chunks.append({'file': '/common/story/chunk-%03d.txt' % (i // CHUNK_SIZE),
                       'start': i, 'count': min(CHUNK_SIZE, len(out) - i), 'nodes': out[i:i + CHUNK_SIZE]})
    return out, chunks, pc_of


def write_story(meta, start, nodes, bg_idx, sp_idx, cg_idx, img, groups):
    title = meta.get('title') or 'Gal 模板'
    out, chunks, pc_of = compile_story(meta, start, nodes, bg_idx, sp_idx, cg_idx)

    if os.path.isdir(STORY):
        for fn in os.listdir(STORY):
            if fn.startswith('chunk-') or fn == 'index.txt':
                os.remove(os.path.join(STORY, fn))
    os.makedirs(STORY, exist_ok=True)
    for c in chunks:
        with io.open(os.path.join(STORY, os.path.basename(c['file'])), 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(c['nodes'], ensure_ascii=False, separators=(',', ':')))

    chapters = []
    if meta.get('chapters'):
        for i, c in enumerate(meta['chapters']):
            chapters.append({'id': 'ch%d' % (i + 1), 'title': c.get('title') or ('第 %d 章' % (i + 1)),
                             'start': pc_of[c['node']]})
    else:
        chapters.append({'id': 'ch1', 'title': '正篇', 'start': 0})

    true_end = 0
    for i, n in enumerate(out):
        if n.get('t') == 'e':
            true_end = i
            break

    idx = {
        'ver': 1, 'title': title, 'nodeCount': len(out), 'chunkSize': CHUNK_SIZE,
        'entry': pc_of[start], 'trueEnd': true_end,
        'chapters': chapters,
        'chunks': [{'file': c['file'], 'start': c['start'], 'count': c['count']} for c in chunks],
    }
    with io.open(os.path.join(STORY, 'index.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(idx, ensure_ascii=False, separators=(',', ':')))

    with io.open(os.path.join(COMMON, 'assets.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/import_pack.py 自动生成，请勿手改\n')
        f.write('// 图片索引表：下标即剧本节点里的资源号\n')
        f.write('export const IMG = [\n')
        for p in img:
            f.write('  %s,\n' % json.dumps(p))
        f.write(']\n')
    with io.open(os.path.join(COMMON, 'cglist.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/import_pack.py 自动生成，请勿手改\n')
        f.write('// CG 鉴赏分组：n 组名 / th 缩略图 / u 解锁判定用下标 / im 组内 IMG 下标\n')
        f.write('export const CGG = [\n')
        for g in groups:
            f.write('  %s,\n' % json.dumps(g, ensure_ascii=False))
        f.write(']\n')
    return len(out), len(chunks)


# ------------------------------------------------------------------ 主流程

def clear_asset_dirs():
    for sub in ('bg', 'sp', 'cg', 't'):
        d = os.path.join(IMG, sub)
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.lower().endswith(('.png', '.jpg', '.jpeg')):
                    os.remove(os.path.join(d, fn))
    d = os.path.join(COMMON, 'voice')
    if os.path.isdir(d):
        for fn in os.listdir(d):
            if fn.lower().endswith('.mp3'):
                os.remove(os.path.join(d, fn))


def main():
    ap = argparse.ArgumentParser(description='把解包后的内容包导入 Vela Gal 模板工程')
    ap.add_argument('--pack', required=True, help='内容包目录（含 meta.json）')
    ap.add_argument('--dry-run', action='store_true', help='只校验并打印，不写入工程')
    ap.add_argument('--no-voice', action='store_true', help='跳过语音转码（保留已有 mp3）')
    args = ap.parse_args()

    pack = os.path.abspath(args.pack)
    meta_path = os.path.join(pack, 'meta.json')
    if not os.path.exists(meta_path):
        fail('找不到 ' + meta_path)
    meta = load_json(meta_path)

    if meta.get('story'):
        nodes = load_json(os.path.join(pack, meta['story']))
    else:
        nodes = meta.get('nodes') or {}
    if isinstance(nodes, list):
        nodes = {n.get('id') or ('n%d' % (i + 1)): n for i, n in enumerate(nodes)}

    start, errs, warns = validate(meta, nodes, pack)
    for w in warns:
        warn(w)
    if errs:
        fail('内容包校验未通过（%d 处）：\n  - ' % len(errs) + '\n  - '.join(errs))

    voice_ids = []
    for key, n in nodes.items():
        vid = voice_id_of(key, n)
        if vid and vid not in voice_ids:
            voice_ids.append(vid)
    sources = resolve_voice_sources(meta, pack, voice_ids)

    title = meta.get('title') or 'Gal 模板'
    print('内容包：%s' % pack)
    print('  标题: %s / 起始节点: %s / 节点: %d' % (title, start, len(nodes)))
    print('  背景: %d  立绘: %d  表情: %d  CG: %d  分组: %d' % (
        len(meta.get('bg') or {}), len(meta.get('sprites') or {}),
        sum(len(s.get('expr') or {}) for s in (meta.get('sprites') or {}).values()),
        len(meta.get('cg') or {}), len(meta.get('cgGroups') or [])))
    print('  需要语音: %d 条，找到源文件 %d 条%s' % (
        len(voice_ids), len(sources),
        ('（缺：%s）' % ', '.join(i for i in voice_ids if i not in sources)) if len(sources) < len(voice_ids) else ''))
    if args.dry_run:
        print('✔ 校验通过（--dry-run，不写入）')
        return 0

    clear_asset_dirs()
    img, bg_idx, sp_idx, cg_idx, groups = import_images(meta, pack, title)
    missing, vstatus = import_voice(meta, pack, voice_ids, args.no_voice)
    if vstatus == 'no-ffmpeg':
        warn('找不到 ffmpeg，语音未转码（设置环境变量 FFMPEG 或安装到 PATH 后重跑，或加 --no-voice）')
    elif missing:
        warn('这些语音 id 没有找到源文件（对应台词会静音）：' + ', '.join(missing))

    count, nchunks = write_story(meta, start, nodes, bg_idx, sp_idx, cg_idx, img, groups)

    total = 0
    files = 0
    for base, _, fs in os.walk(COMMON):
        for fn in fs:
            if fn.lower().endswith(('.png', '.mp3')):
                total += os.path.getsize(os.path.join(base, fn))
                files += 1
    print('✔ 导入完成：%d 个节点 / %d 个分块，%d 个素材（PNG/MP3），共 %.2f MB' % (
        count, nchunks, files, total / 1048576.0))
    print('  下一步: npm run layout && npm run build')
    return 0


if __name__ == '__main__':
    sys.exit(main())
