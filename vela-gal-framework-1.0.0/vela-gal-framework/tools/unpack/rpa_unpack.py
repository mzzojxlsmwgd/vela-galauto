#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ren'Py .rpa 归档解包器（只读原包，不修改原游戏；安全反序列化，不执行 pickle 代码）。

支持的归档头
------------
- RPA-2.0
    ``RPA-2.0 <index_offset hex16>\\n``
    索引 = zlib(pickle({name: [(offset, length), ...]}))，偏移/长度不加密。
- RPA-3.0 / RPA-3.2
    ``RPA-3.0 <index_offset hex16> <key hex8>\\n``
    索引 = zlib(pickle({name: [(offset, length, start_bytes), ...]}))，
    offset 与 length 都要 XOR key；``start_bytes`` 是拼在数据前的明文前缀。
- 自定义魔数（不少国 gal 只改名字，例如 ``ZiX-12A``）
    结构与 RPA-3.0 完全一致：``<MAGIC> <offset hex16> <key hex8>\\n``。
    本脚本不限定魔数，只要第一行是「3 段、第一段含 '-'、后两段是十六进制」就按 RPA-3 处理。

用法
----
  python rpa_unpack.py list    <archive.rpa> [--filter 子串]
  python rpa_unpack.py tree    <archive.rpa> [--depth 2]
  python rpa_unpack.py extract <archive.rpa> <out_dir> [--filter 子串] [--only .png,.ogg]
  python rpa_unpack.py verify  <archive.rpa>

退出码：0 成功；1 参数/格式错误；2 有文件校验失败（verify）。
依赖：仅 Python 3 标准库。
"""
import argparse
import io
import os
import pickle
import sys
import zlib
from collections import OrderedDict, defaultdict

# 只允许索引里可能出现的基础类型，避免为了读目录而执行任意 pickle 指令
SAFE_NAMES = {'dict', 'list', 'tuple', 'set', 'frozenset', 'str', 'bytes', 'bytearray',
              'int', 'float', 'bool', 'NoneType'}
PY2_ALIAS = {'unicode': 'str', 'long': 'int'}


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        # Python 3 的 pickle 写 builtins.*，Python 2 / Ren'Py 的 protocol 2 写 __builtin__.*
        if module in ('builtins', '__builtin__'):
            name = PY2_ALIAS.get(name, name)
            if name in SAFE_NAMES:
                return super().find_class('builtins', name)
        if module == 'collections' and name == 'OrderedDict':
            return super().find_class(module, name)
        raise pickle.UnpicklingError('拒绝加载 %s.%s（索引里不应出现自定义类）' % (module, name))


class Archive(object):
    def __init__(self, path):
        self.path = path
        self.magic = ''
        self.version = ''
        self.key = 0
        self.index = {}          # name -> [(offset, length, start_bytes), ...]
        with open(path, 'rb') as f:
            head = f.readline(512)
            parts = head.split()
            if len(parts) < 2 or b'-' not in parts[0]:
                raise ValueError('认不出归档头：%r' % head[:60])
            self.magic = parts[0].decode('ascii', 'replace')
            try:
                offset = int(parts[1], 16)
            except ValueError:
                raise ValueError('索引偏移不是十六进制：%r' % parts[1])
            if self.magic.startswith('RPA-2'):
                self.version = '2.0'
                self.key = 0
            else:
                # RPA-3.0 / 3.2 / 自定义魔数
                self.version = '3.x' if self.magic.startswith('RPA-') else '3.x(custom)'
                self.key = int(parts[2], 16) if len(parts) > 2 else 0
            f.seek(offset)
            raw = zlib.decompress(f.read())
        idx = SafeUnpickler(io.BytesIO(raw)).load()
        if not isinstance(idx, dict):
            raise ValueError('索引不是 dict：%r' % type(idx))
        for name, entries in idx.items():
            fixed = []
            for ent in entries:
                if len(ent) == 2:
                    o, d = ent
                    start = b''
                else:
                    o, d, start = ent[0], ent[1], ent[2]
                    if start is None:
                        start = b''
                    elif isinstance(start, str):
                        start = start.encode('latin-1')
                if self.version != '2.0':
                    o, d = o ^ self.key, d ^ self.key
                fixed.append((o, d, start))
            self.index[str(name)] = fixed

    def names(self, filt=None):
        names = sorted(self.index)
        if filt:
            names = [n for n in names if filt in n]
        return names

    def read(self, name):
        parts = []
        with open(self.path, 'rb') as f:
            for offset, length, start in self.index[name]:
                f.seek(offset)
                data = f.read(length)
                if len(data) != length:
                    raise IOError('%s 数据被截断（期望 %d，读到 %d）' % (name, length, len(data)))
                parts.append(start + data)
        return b''.join(parts)

    def size(self, name):
        return sum(len(start) + length for offset, length, start in self.index[name])


def human(n):
    if n >= 1073741824:
        return '%.2f GB' % (n / 1073741824.0)
    if n >= 1048576:
        return '%.2f MB' % (n / 1048576.0)
    if n >= 1024:
        return '%.1f KB' % (n / 1024.0)
    return '%d B' % n


def safe_join(root, name):
    rel = name.replace('\\', '/').lstrip('/')
    dest = os.path.normpath(os.path.join(root, rel))
    root_n = os.path.normpath(root)
    if dest != root_n and not dest.startswith(root_n + os.sep):
        raise ValueError('拒绝写到目标目录之外：%s' % name)
    return dest


def cmd_list(arc, args):
    names = arc.names(args.filter)
    print('%s · 版本 %s · 密钥 0x%x · 条目 %d · 合计 %s' % (
        arc.magic, arc.version, arc.key, len(arc.index),
        human(sum(arc.size(n) for n in arc.index))))
    if args.filter:
        print('过滤 %r 后 %d 条' % (args.filter, len(names)))
        for n in names[:args.limit]:
            print('%12s  %s' % (human(arc.size(n)), n))
        if len(names) > args.limit:
            print('  … 其余 %d 条用 --limit 调整' % (len(names) - args.limit))
        return 0
    by = defaultdict(lambda: [0, 0])
    for n in arc.index:
        ext = n.rsplit('.', 1)[-1].lower() if '.' in n.rsplit('/', 1)[-1] else '(无扩展名)'
        by[ext][0] += 1
        by[ext][1] += arc.size(n)
    print('%-12s %6s %12s' % ('扩展名', '个数', '体积'))
    for ext, (cnt, sz) in sorted(by.items(), key=lambda x: -x[1][1]):
        print('%-12s %6d %12s' % (ext, cnt, human(sz)))
    return 0


def cmd_tree(arc, args):
    names = arc.names(args.filter)
    dirs = defaultdict(lambda: [0, 0])
    for n in names:
        parts = n.split('/')
        for i in range(1, min(len(parts), args.depth + 1)):
            d = '/'.join(parts[:i]) + '/'
            dirs[d][0] += 1
            dirs[d][1] += arc.size(n)
    for d in sorted(dirs):
        depth = d.rstrip('/').count('/')
        print('%s%-30s %5d 个  %10s' % ('  ' * depth, d.rsplit('/', 2)[-2] + '/', dirs[d][0], human(dirs[d][1])))
    return 0


def cmd_extract(arc, args):
    names = arc.names(args.filter)
    if args.only:
        exts = tuple(e.strip().lower() for e in args.only.split(',') if e.strip())
        names = [n for n in names if n.lower().endswith(exts)]
    if not names:
        print('没有匹配的文件')
        return 1
    os.makedirs(args.out_dir, exist_ok=True)
    total = 0
    for i, n in enumerate(names, 1):
        dest = safe_join(args.out_dir, n)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        data = arc.read(n)
        with open(dest, 'wb') as o:
            o.write(data)
        total += len(data)
        if i % 200 == 0:
            print('  %d/%d …' % (i, len(names)), flush=True)
    print('✔ 解包 %d 个文件 / %s → %s' % (len(names), human(total), os.path.abspath(args.out_dir)))
    return 0


def cmd_verify(arc, args):
    bad = 0
    for n in arc.names(args.filter):
        try:
            data = arc.read(n)
            if len(data) != arc.size(n):
                bad += 1
                print('长度不符：%s' % n)
        except Exception as e:
            bad += 1
            print('读取失败：%s（%s）' % (n, e))
    print('校验 %d 个条目，失败 %d' % (len(arc.names(args.filter)), bad))
    return 2 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='Ren\'Py .rpa 归档解包器（RPA-2.0 / 3.0 / 3.2 / 自定义魔数）')
    sub = ap.add_subparsers(dest='cmd')

    p_list = sub.add_parser('list', help='按扩展名汇总，或按子串过滤列出文件')
    p_list.add_argument('archive')
    p_list.add_argument('--filter', default='')
    p_list.add_argument('--limit', type=int, default=80)
    p_list.set_defaults(func=cmd_list)

    p_tree = sub.add_parser('tree', help='按目录汇总')
    p_tree.add_argument('archive')
    p_tree.add_argument('--filter', default='')
    p_tree.add_argument('--depth', type=int, default=2)
    p_tree.set_defaults(func=cmd_tree)

    p_ex = sub.add_parser('extract', help='解包到目录（默认全部）')
    p_ex.add_argument('archive')
    p_ex.add_argument('out_dir')
    p_ex.add_argument('--filter', default='', help='只解包文件名包含该子串的条目')
    p_ex.add_argument('--only', default='', help='只解包这些扩展名，逗号分隔，如 .png,.ogg')
    p_ex.set_defaults(func=cmd_extract)

    p_ver = sub.add_parser('verify', help='逐个读取并校验长度')
    p_ver.add_argument('archive')
    p_ver.add_argument('--filter', default='')
    p_ver.set_defaults(func=cmd_verify)

    args = ap.parse_args(argv)
    if not getattr(args, 'func', None):
        ap.print_help()
        return 1
    try:
        arc = Archive(args.archive)
    except Exception as e:
        print('✖ 打不开归档：%s' % e, file=sys.stderr)
        return 1
    return args.func(arc, args)


if __name__ == '__main__':
    sys.exit(main())
