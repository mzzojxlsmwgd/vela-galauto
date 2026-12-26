#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读 KiriKiri 的 .xp3 归档：列清单、按需提取。

XP3 是 KiriKiri 的资源归档格式，结构很规整，不需要外部工具：

    magic      11 字节  "XP3\\r\\n \\n\\x1a\\x8b\\x67\\x01"
    index_off   8 字节  小端，索引区起点
    索引区      chunk("File") { chunk("File")* }，每个内层 File 是一个文件条目
    文件条目    chunk("info") + chunk("segm")
                info 里是 FileName / FilePath / FileSize，可能被 zlib 压过（flags & 1）
                segm 是若干段，每段带 flags / offset / 原始大小 / 压缩后大小

    每段若 flags & 1 则 zlib 压缩；段要按顺序拼起来才是完整文件。

用法:
  python tools/port/xp3.py list  <x.xp3> [过滤子串]
  python tools/port/xp3.py info  <x.xp3>
  python tools/port/xp3.py get   <x.xp3> <包内路径> <输出文件>
  python tools/port/xp3.py extract <x.xp3> <输出目录> [过滤子串]
"""
import io
import os
import struct
import sys
import zlib

MAGIC = b'XP3\r\n \n\x1a\x8b\x67\x01'


def _u32(f):
    return struct.unpack('<I', f.read(4))[0]


def _u64(f):
    return struct.unpack('<Q', f.read(8))[0]


def _tag(f):
    return f.read(4)


def parse_info(buf):
    """info 区是一串 tag(4) + len(2) + data。文件名是 UTF-16LE。"""
    out = {}
    p = 0
    while p + 6 <= len(buf):
        tag = buf[p:p + 4]
        n = struct.unpack('<H', buf[p + 4:p + 6])[0]
        val = buf[p + 6:p + 6 + n]
        p += 6 + n
        if tag in (b'FileName', b'FilePath'):
            out[tag.decode()] = val.decode('utf-16-le', 'replace').rstrip('\x00')
        elif tag == b'FileSize':
            out['FileSize'] = struct.unpack('<Q', val[:8])[0] if len(val) >= 8 else 0
        elif tag == b'adlr':
            pass
        else:
            out.setdefault('other', []).append((tag.decode('latin-1'), len(val)))
    return out


def parse_segm(buf):
    """segm 区是若干段：flags(4) offset(8) 原始大小(8) 压缩后大小(8)，可重复。"""
    segs = []
    p = 0
    while p + 28 <= len(buf):
        flags, off, raw, comp = struct.unpack('<IQQQ', buf[p:p + 28])
        p += 28
        segs.append((flags, off, raw, comp))
    return segs


def entries(path):
    """遍历归档，产出 (包内路径, 大小, 段表)。不读文件内容，很快。"""
    with open(path, 'rb') as f:
        if f.read(11) != MAGIC:
            raise ValueError('不是 XP3 文件：%s' % path)
        index_off = _u64(f)
        f.seek(index_off)
        if _tag(f) != b'File':
            raise ValueError('索引区不是 File chunk：%s' % path)
        index_size = _u64(f)
        end = index_off + 16 + index_size
        while f.tell() < end:
            t = _tag(f)
            if t != b'File':
                break
            entry_size = _u64(f)
            entry_start = f.tell()
            info, segs = {}, []
            while f.tell() - entry_start < entry_size:
                ct = _tag(f)
                csize = _u64(f)
                body = f.read(csize)
                if ct == b'info':
                    flags = struct.unpack('<I', body[:4])[0]
                    if flags & 1:
                        body = zlib.decompress(body[12:])
                    else:
                        body = body[4:]
                    info = parse_info(body)
                elif ct == b'segm':
                    segs = parse_segm(body)
            f.seek(entry_start + entry_size)
            try:
                _u64(f)          # 条目末尾重复一次的 size
            except struct.error:
                pass
            name = info.get('FilePath') or ''
            fn = info.get('FileName') or ''
            full = (name.rstrip('/') + '/' + fn).lstrip('/') if name else fn
            yield full, info.get('FileSize', 0), segs


def read_file(path, want, segs):
    out = bytearray()
    with open(path, 'rb') as f:
        for flags, off, raw, comp in segs:
            f.seek(off)
            data = f.read(comp)
            if flags & 1:
                data = zlib.decompress(data)
            out += data
    return bytes(out)


def fmt_size(n):
    for u in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or u == 'GB':
            return '%.1f %s' % (n, u) if u != 'B' else '%d B' % n
        n /= 1024.0


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cmd, arc = sys.argv[1], sys.argv[2]

    if cmd == 'list':
        flt = sys.argv[3] if len(sys.argv) > 3 else None
        n = 0
        total = 0
        for name, size, segs in entries(arc):
            n += 1
            total += size
            if flt and flt.lower() not in name.lower():
                continue
            print('%10s  %s' % (fmt_size(size), name))
        print('--- %d 个文件，合计 %s ---' % (n, fmt_size(total)))
        return 0

    if cmd == 'info':
        from collections import Counter
        ext = Counter()
        n = 0
        total = 0
        for name, size, segs in entries(arc):
            n += 1
            total += size
            e = os.path.splitext(name)[1].lower() or '(无扩展名)'
            ext[e] += 1
        print('%s: %d 个文件，合计 %s' % (arc, n, fmt_size(total)))
        for e, c in ext.most_common(30):
            print('  %-14s %5d' % (e, c))
        return 0

    if cmd == 'get':
        want, dest = sys.argv[3], sys.argv[4]
        for name, size, segs in entries(arc):
            if name == want:
                data = read_file(arc, name, segs)
                os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
                with open(dest, 'wb') as f:
                    f.write(data)
                print('%s → %s（%s）' % (name, dest, fmt_size(len(data))))
                return 0
        print('归档里没有：%s' % want)
        return 1

    if cmd == 'extract':
        outdir = sys.argv[3]
        flt = sys.argv[4] if len(sys.argv) > 4 else None
        n = 0
        for name, size, segs in entries(arc):
            if flt and flt.lower() not in name.lower():
                continue
            dest = os.path.join(outdir, name.replace('/', os.sep))
            data = read_file(arc, name, segs)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(data)
            n += 1
            if n % 100 == 0:
                print('  %d 个...' % n)
        print('解出 %d 个 → %s' % (n, outdir))
        return 0

    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
