#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""剧本完整性检查（在 template-app 根目录运行）：

    python tools/check_story.py

检查 src/common/story/index.txt + chunk-*.txt + assets.js + cglist.js + 素材文件，
抓「能构建、能安装，但玩起来是坏的」那类问题：
  - 分块表 / 下标不一致、节点越界、选项自环
  - 跳转直接收束到结局（分支被吞）、结局节点缺失、从入口不可达
  - 章节起点越界 / 近似等距（均分伪造）/ 标题与背景图同名
  - 垃圾台词（把命令名、角色名当文本）、未翻译日文、残留标记
  - 图片下标越界 / 类型不对、立绘整组未使用、立绘长期不清空
  - 说话人比例过低、语音文件缺失
只用标准库，不需要 Pillow。发现「错误」时退出码为 1；只有警告时退出码为 0。
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict, deque

ROOT = os.getcwd()
COMMON = os.path.join(ROOT, 'src', 'common')
STORY = os.path.join(COMMON, 'story')

SLOTS = ('l', 'c', 'r', 'b', 'd', 'i', 'j')
CMD_NAMES = {
    'MessageWindow', 'MessageWindowMono', 'Bg', 'BgEvent', 'BgEventOff', 'CharacterOff',
    'Character', 'Selection', 'Jump', 'Label', 'Wait', 'PageWait', 'PageWaitSkippable',
    'Tween', 'MoveBy', 'Shake', 'FadeIn', 'FadeOut', 'Se', 'StopSe', 'Bgm', 'StopBgm',
    'EndScenario', 'NextScenario', 'Scene', 'StopVoice', 'Video', 'Title', 'Ending',
    'Input', 'Map', 'Sprite', 'Pause', 'TRUE', 'FALSE',
}
KANA_RE = re.compile(r'[\u3040-\u309f\u30a0-\u30ff]')
KATA_RE = re.compile(r'^[\u30a0-\u30ffー・]+$')
HIRA_RE = re.compile(r'^[\u3040-\u309fー・]+$')
ASCII_RE = re.compile(r'^[A-Za-z0-9_=\-/<>.,:;!?()\[\] ]+$')
TAG_RE = re.compile(r'<[^>]{1,24}>')


class Report:
    def __init__(self):
        self.errors = []
        self.warns = []
        self._cat = Counter()
        self._cat_shown = {}
        self._suppressed = Counter()

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg, cat=None, limit=6):
        if cat:
            self._cat[cat] += 1
            if self._cat[cat] > limit:
                self._suppressed[cat] += 1
                return
        self.warns.append(msg)


def read_text(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def load_js_array(path, var):
    """读 assets.js / cglist.js 里的数组字面量（兼容 JSON 与未加引号的 key / 尾逗号）。"""
    s = read_text(path)
    m = re.search(r'\b' + re.escape(var) + r'\s*=\s*\[', s)
    if not m:
        raise ValueError('找不到 %s 数组：%s' % (var, path))
    start = s.index('[', m.start())
    depth, i, in_str, esc = 0, start, None, False
    while i < len(s):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == in_str:
                in_str = None
        else:
            if ch in '"\'':
                in_str = ch
            elif ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    break
        i += 1
    raw = s[start:i + 1]
    raw = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', raw)
    raw = re.sub(r',\s*([\]}])', r'\1', raw)
    return json.loads(raw)


def img_kind(path):
    for k in ('bg', 'sp', 'cg', 't'):
        if '/img/%s/' % k in path:
            return k
    return 'other'


def main():
    rep = Report()
    if not os.path.isdir(STORY):
        print('✘ 找不到 %s' % STORY)
        return 1
    idx_path = os.path.join(STORY, 'index.txt')
    if not os.path.isfile(idx_path):
        print('✘ 找不到 story/index.txt（先跑 gen_assets.py 或 import_pack.py）')
        return 1
    try:
        idx = json.loads(read_text(idx_path))
    except Exception as e:
        print('✘ story/index.txt 不是合法 JSON：%s' % e)
        return 1

    # ---------- 分块表 ----------
    chunks = idx.get('chunks') or []
    node_count = idx.get('nodeCount')
    nodes = []
    expect_start = 0
    if not chunks:
        rep.err('index.txt 没有 chunks')
    for ci, c in enumerate(chunks):
        fn = c.get('file') or ''
        p = os.path.join(ROOT, 'src', fn.lstrip('/')) if fn.startswith('/common/') else os.path.join(STORY, os.path.basename(fn))
        if c.get('start') != expect_start:
            rep.err('chunks[%d].start=%r，期望 %d（分块不连续）' % (ci, c.get('start'), expect_start))
        if not os.path.isfile(p):
            rep.err('缺少分块文件：%s' % fn)
            continue
        try:
            arr = json.loads(read_text(p))
        except Exception as e:
            rep.err('分块 %s 不是合法 JSON：%s' % (fn, e))
            continue
        if not isinstance(arr, list):
            rep.err('分块 %s 不是数组' % fn)
            continue
        if len(arr) != c.get('count'):
            rep.err('分块 %s 实际 %d 条，index 写 %r 条' % (fn, len(arr), c.get('count')))
        expect_start += len(arr)
        nodes.extend(arr)
    if isinstance(node_count, int) and node_count != len(nodes):
        rep.err('index.nodeCount=%d，实际读出 %d 条' % (node_count, len(nodes)))
    if not nodes:
        print('✘ 剧本为空')
        return 1
    n = len(nodes)

    entry = idx.get('entry', 0)
    if not (isinstance(entry, int) and 0 <= entry < n):
        rep.err('index.entry=%r 越界' % (entry,))
        entry = 0
    true_end = idx.get('trueEnd', 0)

    # ---------- 图片 / CG 表 ----------
    IMG, CGG = [], []
    try:
        IMG = load_js_array(os.path.join(COMMON, 'assets.js'), 'IMG')
    except Exception as e:
        rep.err('assets.js 解析失败：%s' % e)
    try:
        CGG = load_js_array(os.path.join(COMMON, 'cglist.js'), 'CGG')
    except Exception as e:
        rep.err('cglist.js 解析失败：%s' % e)
    kinds = [img_kind(p) for p in IMG]
    for i, p in enumerate(IMG):
        fp = os.path.join(ROOT, 'src', p.lstrip('/'))
        if not os.path.isfile(fp):
            rep.err('IMG[%d] 指向的文件不存在：%s' % (i, p))

    # ---------- 逐节点检查 ----------
    type_count = Counter()
    speakers = Counter()
    named_say = 0
    say_count = 0
    used_img = set()
    used_sp = set()
    bg_titles = set()
    for p in IMG:
        if img_kind(p) == 'bg':
            b = os.path.basename(p).rsplit('.', 1)[0]
            bg_titles.add(b)
            for pre in ('bg_', 'bg_背景_', '背景_'):
                if b.startswith(pre):
                    bg_titles.add(b[len(pre):])
    seen_text = Counter()
    cs_runs = []
    cur_state = None
    cur_run = 0
    cur_bg = None
    run_bg_changes = 0
    sp_by_char = defaultdict(set)
    for i, p in enumerate(IMG):
        if kinds[i] == 'sp':
            m = re.match(r'sp_([a-z0-9]+)_', os.path.basename(p))
            if m:
                sp_by_char[m.group(1)].add(i)

    def check_fx(i, fx):
        if fx is None:
            return
        items = fx if isinstance(fx, list) else [fx]
        for it in items:
            if it == 'flash':
                continue
            if isinstance(it, dict) and it.get('kind') == 'flash':
                continue
            if isinstance(it, dict) and it.get('kind') == 'shake':
                if it.get('axis', 'xy') not in ('x', 'y', 'xy'):
                    rep.warn('节点 %d 的 shake.axis=%r 非法' % (i, it.get('axis')))
                amp = it.get('amplitude', 4)
                if not isinstance(amp, (int, float)) or not (1 <= amp <= 16):
                    rep.warn('节点 %d 的 shake.amplitude=%r 超出 1~16' % (i, amp))
                continue
            rep.warn('节点 %d 的 fx 无法识别：%r' % (i, it))

    for i, nd in enumerate(nodes):
        if not isinstance(nd, dict):
            rep.err('节点 %d 不是对象' % i)
            continue
        t = nd.get('t')
        type_count[t] += 1
        if t == 's':
            say_count += 1
            x = nd.get('x')
            if not isinstance(x, str) or not x.strip():
                rep.err('节点 %d：s 节点文本为空' % i)
                x = ''
            who = nd.get('n', '')
            if not isinstance(who, str):
                rep.err('节点 %d：n 不是字符串' % i)
                who = ''
            if who.strip():
                named_say += 1
                speakers[who.strip()] += 1
                if len(who) > 14:
                    rep.warn('节点 %d：说话人字段过长（%r），疑似把台词当成了人名' % (i, who[:20]))
            s = x.strip()
            if s in CMD_NAMES:
                rep.err('节点 %d：台词是命令名 %r（多半是缺少译文时抓到了下一条命令）' % (i, s))
            if 'Assets/' in x:
                rep.err('节点 %d：台词里混入资源路径：%r' % (i, x[:40]))
            if x.startswith('//'):
                rep.warn('节点 %d：台词以 // 开头（注释没过滤？）：%r' % (i, x[:40]))
            if TAG_RE.search(x):
                rep.warn('节点 %d：台词残留标记：%r' % (i, x[:40]))
            core = re.sub(r'[・ー…。、\s]', '', s)
            if core and len(core) >= 2 and (KATA_RE.match(core) or HIRA_RE.match(core)):
                rep.warn('节点 %d：台词全是假名（疑似未翻译的角色名）：%r' % (i, s[:20]), cat='kana_only')
            kana = [c for c in KANA_RE.findall(x) if c not in '・ー']
            body = re.sub(r'\s', '', x)
            if len(kana) >= 3 and body and len(kana) / len(body) >= 0.35:
                rep.warn('节点 %d：疑似未翻译日文：%r' % (i, s[:30]), cat='jp')
            if ASCII_RE.match(s) and len(s) >= 3 and re.search(r'[A-Za-z]{3,}', s):
                rep.warn('节点 %d：台词是纯 ASCII：%r' % (i, s[:30]), cat='ascii')
            if len(s) > 2:
                seen_text[s] += 1
            bg = nd.get('bg')
            if bg is not None:
                if not isinstance(bg, int) or not (bg == -1 or (0 <= bg < len(IMG) and kinds[bg] == 'bg')):
                    rep.err('节点 %d：bg=%r 越界或不是背景图' % (i, bg))
                elif bg >= 0:
                    used_img.add(bg)
            cg = nd.get('cg')
            if cg is not None:
                if not isinstance(cg, int) or not (cg == -1 or (0 <= cg < len(IMG) and kinds[cg] == 'cg')):
                    rep.err('节点 %d：cg=%r 越界或不是 CG 图' % (i, cg))
                elif cg >= 0:
                    used_img.add(cg)
            cs = nd.get('cs')
            if cs is not None:
                if not isinstance(cs, list):
                    rep.err('节点 %d：cs 不是数组' % i)
                else:
                    for c in cs:
                        if not isinstance(c, dict) or c.get('s') not in SLOTS:
                            rep.err('节点 %d：cs 槽位非法 %r' % (i, c))
                            continue
                        ii = c.get('i')
                        if not isinstance(ii, int) or not (0 <= ii < len(IMG)) or kinds[ii] != 'sp':
                            rep.err('节点 %d：cs 立绘下标 %r 越界或不是立绘' % (i, ii))
                        else:
                            used_img.add(ii)
                            used_sp.add(ii)
            if 'fx' in nd:
                check_fx(i, nd.get('fx'))
            vo = nd.get('vo')
            if vo is not None and not isinstance(vo, str):
                rep.err('节点 %d：vo 不是字符串' % i)
            # 立绘状态连续性
            if cs is not None and isinstance(cs, list):
                st = tuple(sorted((c.get('s'), c.get('i')) for c in cs if isinstance(c, dict)))
            else:
                st = cur_state
            cur_state = st
            if st:
                cur_run += 1
                if bg is not None and bg >= 0 and cur_bg is not None and bg != cur_bg:
                    run_bg_changes += 1
                cur_bg = bg if (bg is not None and bg >= 0) else cur_bg
            else:
                if cur_run > 0:
                    cs_runs.append((cur_run, run_bg_changes, i - cur_run))
                cur_run, run_bg_changes, cur_bg = 0, 0, None
        elif t == 'o':
            opts = nd.get('o')
            if not isinstance(opts, list) or not opts:
                rep.err('节点 %d：选项为空' % i)
                continue
            for k, o in enumerate(opts):
                if not isinstance(o, dict):
                    rep.err('节点 %d：选项 %d 不是对象' % (i, k))
                    continue
                if not (o.get('x') or '').strip():
                    rep.warn('节点 %d：选项 %d 文案为空' % (i, k))
                j = o.get('j')
                if not isinstance(j, int) or not (0 <= j < n):
                    rep.err('节点 %d：选项 %d 目标 j=%r 越界' % (i, k, j))
                elif j == i:
                    rep.err('节点 %d：选项 %d 指向自己（死循环）' % (i, k))
                elif j == i + 1:
                    pass
        elif t == 'j':
            j = nd.get('j')
            if not isinstance(j, int) or not (0 <= j < n):
                rep.err('节点 %d：跳转目标 j=%r 越界' % (i, j))
            elif j == i:
                rep.err('节点 %d：跳转指向自己（死循环）' % i)
            elif nodes[j].get('t') == 'e' and j - i > 64:
                rep.warn('节点 %d 直接跳到结局节点 %d（跨 %d 个节点，疑似分支被吞）' % (i, j, j - i))
        elif t == 'e':
            if not (nd.get('x') or '').strip():
                rep.warn('节点 %d：结局文案为空' % i)
        elif t in ('c',):
            pass
        elif t in ('f', 'sf', 'cj'):
            pass
        else:
            rep.warn('节点 %d：未知节点类型 %r' % (i, t))

    if cur_run > 0:
        cs_runs.append((cur_run, run_bg_changes, n - cur_run))
    if cs_runs:
        longest = max(cs_runs)
        if longest[0] > 250 and longest[1] >= 2:
            rep.warn('同一组立绘连续保持 %d 个节点（期间换过 %d 次背景），疑似漏处理角色退场 / CharacterOff'
                     % (longest[0], longest[1]))

    # ---------- 结局 / 可达性 ----------
    e_nodes = [i for i, nd in enumerate(nodes) if nd.get('t') == 'e']
    if not e_nodes:
        rep.err('剧本里没有任何 e 结局节点')
    if not (isinstance(true_end, int) and true_end in e_nodes):
        rep.err('index.trueEnd=%r 不是 e 结局节点（e 节点：%r）' % (true_end, e_nodes[:8]))
    reachable = [False] * n
    dq = deque([entry])
    reachable[entry] = True
    while dq:
        i = dq.popleft()
        nd = nodes[i]
        t = nd.get('t')
        nxt = []
        if t == 's' or t in ('c', 'f', 'sf', 'cj') or t not in ('o', 'j', 'e'):
            if i + 1 < n:
                nxt.append(i + 1)
        elif t == 'j':
            j = nd.get('j')
            if isinstance(j, int) and 0 <= j < n:
                nxt.append(j)
        elif t == 'o':
            for o in (nd.get('o') or []):
                j = o.get('j') if isinstance(o, dict) else None
                if isinstance(j, int) and 0 <= j < n:
                    nxt.append(j)
        for k in nxt:
            if not reachable[k]:
                reachable[k] = True
                dq.append(k)
    unreach = [i for i in range(n) if not reachable[i]]
    if unreach:
        rep.warn('有 %d 个节点从入口不可达（如 %r），疑似死节点' % (len(unreach), unreach[:6]))

    # ---------- 章节 ----------
    chapters = idx.get('chapters') or []
    starts = []
    titles = []
    for ci, c in enumerate(chapters):
        st = c.get('start')
        if not isinstance(st, int) or not (0 <= st < n):
            rep.err('chapters[%d].start=%r 越界' % (ci, st))
            continue
        starts.append(st)
        titles.append((c.get('title') or '').strip())
    if not chapters:
        rep.warn('index.txt 没有 chapters（章节页会为空）')
    if starts:
        if starts[0] != 0:
            rep.warn('第一章起点不是 0（是 %d）' % starts[0])
        if starts != sorted(starts) or len(set(starts)) != len(starts):
            rep.err('chapters.start 不是严格递增：%r' % starts)
        if len(starts) >= 4:
            gaps = [b - a for a, b in zip(starts, starts[1:])]
            avg = sum(gaps) / len(gaps)
            if avg > 0 and max(gaps) - min(gaps) <= max(3, 0.02 * avg):
                rep.warn('章节起点近似等距（%d 章，间隔约 %d），疑似按节点数均分而不是真实章节边界'
                         % (len(starts), round(avg)))
        dup = [t for t, c in Counter(titles).items() if t and c > 1]
        if dup:
            rep.warn('章节标题重复：%r' % dup[:6])
        bg_named = [t for t in titles if t and t in bg_titles]
        if bg_named:
            rep.warn('章节标题与背景图同名（不像章节名）：%r' % bg_named[:6])

    # ---------- CG 分组 ----------
    for gi, g in enumerate(CGG):
        if not isinstance(g, dict):
            rep.err('CGG[%d] 不是对象' % gi)
            continue
        for ii in (g.get('im') or []):
            if not (isinstance(ii, int) and 0 <= ii < len(IMG) and kinds[ii] == 'cg'):
                rep.err('CGG[%d] im 下标 %r 越界或不是 CG' % (gi, ii))
        u = g.get('u')
        if u is not None and not (isinstance(u, int) and 0 <= u < len(IMG) and kinds[u] == 'cg'):
            rep.err('CGG[%d] u=%r 越界或不是 CG' % (gi, u))
        th = g.get('th')
        if th:
            fp = os.path.join(ROOT, 'src', th.lstrip('/'))
            if not os.path.isfile(fp):
                rep.warn('CGG[%d] 缩略图不存在：%s' % (gi, th))

    # ---------- 立绘使用情况 ----------
    for ch, ids in sorted(sp_by_char.items()):
        used = len(ids & used_sp)
        if used == 0:
            rep.warn('角色立绘整组未使用：%s（%d 张）' % (ch, len(ids)))
    sp_all = set(i for i, k in enumerate(kinds) if k == 'sp')
    if len(sp_all) >= 20:
        unused = len(sp_all - used_sp)
        if unused / len(sp_all) > 0.5:
            rep.warn('立绘有 %d/%d 张未被使用（超过一半），请确认表情映射表是否漏项' % (unused, len(sp_all)))

    # ---------- 说话人比例 ----------
    if say_count >= 50:
        ratio = named_say / say_count
        if ratio < 0.35:
            rep.warn('带说话人的台词只有 %d/%d（%.0f%%），低于 35%%：请确认不是说话人解析失败'
                     % (named_say, say_count, ratio * 100))

    # ---------- 语音 ----------
    voice_dir = os.path.join(COMMON, 'voice')
    vo_used = [nd.get('vo') for nd in nodes if isinstance(nd, dict) and nd.get('vo')]
    if os.path.isdir(voice_dir):
        files = set(os.listdir(voice_dir))
        if files and not vo_used:
            rep.warn('voice 目录有 %d 个文件，但剧本里没有任何节点写 vo（语音未接入）' % len(files))
        if vo_used:
            miss = sorted(set(v for v in vo_used if (v + '.mp3') not in files))
            if miss:
                rep.err('有 %d 个 vo 找不到对应 mp3（如 %r）' % (len(miss), miss[:5]))
    elif vo_used:
        rep.err('剧本里有 vo 字段，但没有 src/common/voice 目录')

    # ---------- 汇总输出 ----------
    print('剧本：%s' % (idx.get('title') or '（无标题）'))
    print('节点：%d（%s）  分块：%d  入口：%d  真结局：%s'
          % (n, ' '.join('%s=%d' % (k, v) for k, v in sorted(type_count.items(), key=lambda x: str(x[0]))),
             len(chunks), entry, true_end))
    print('章节：%d %s' % (len(chapters), [t for t in titles][:12]))
    print('图片：%d（%s）  立绘使用：%d/%d  语音节点：%d'
          % (len(IMG), ' '.join('%s=%d' % (k, v) for k, v in sorted(Counter(kinds).items())),
             len(used_sp), len(sp_all), sum(1 for v in vo_used if v)))
    print('说话人：%d 种，带名台词 %d/%d（%.0f%%）  %s'
          % (len(speakers), named_say, say_count, (named_say * 100.0 / say_count) if say_count else 0,
             '、'.join('%s×%d' % (k, v) for k, v in speakers.most_common(8))))
    for m in rep.errors:
        print('✘ ' + m)
    for m in rep.warns:
        print('⚠ ' + m)
    for cat, cnt in rep._suppressed.items():
        print('⚠ （同类 %s 还有 %d 条未列出）' % (cat, cnt))
    total_warn = len(rep.warns) + sum(rep._suppressed.values())
    print('合计：错误 %d，警告 %d' % (len(rep.errors), total_warn))
    if rep.errors:
        print('✘ 未通过：先修上面的错误（提示见 vela-gal-framework/docs/PITFALLS.md）')
        return 1
    print('✔ 通过：剧本结构、跳转、章节、素材下标检查通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
