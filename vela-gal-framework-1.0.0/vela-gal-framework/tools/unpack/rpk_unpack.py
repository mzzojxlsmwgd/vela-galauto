#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出 / 解包 Vela 快应用 rpk（rpk 本质是 zip 归档）。

用法:
  python tools/unpack/rpk_unpack.py list    app.rpk
  python tools/unpack/rpk_unpack.py tree    app.rpk
  python tools/unpack/rpk_unpack.py extract app.rpk out_dir [--only .js,.json]
  python tools/unpack/rpk_unpack.py cat     app.rpk pages/game/game.js

说明:
  - 只读归档，不依赖 aiot-toolkit；Python 3.7+ 标准库即可。
  - 页面脚本在 rpk 里是 webpack 打包后的明文 JS（不是字节码），可以直接 cat 出来看。
  - 解包出来的内容用于核对产物 / 学习页面写法；要改工程请改 src/ 后重新构建。
"""
import argparse
import os
import sys
import zipfile


def safe_name(name):
    name = name.replace('\\', '/')
    while name.startswith('/'):
        name = name[1:]
    parts = [p for p in name.split('/') if p not in ('', '.', '..')]
    return '/'.join(parts)


def main():
    ap = argparse.ArgumentParser(description='列出 / 解包 Vela rpk')
    ap.add_argument('action', choices=['list', 'tree', 'extract', 'cat'])
    ap.add_argument('rpk')
    ap.add_argument('target', nargs='?', help='extract: 输出目录；cat: 包内路径')
    ap.add_argument('--only', default='', help='extract 时只解指定后缀，逗号分隔，如 .js,.json')
    args = ap.parse_args()

    if not os.path.exists(args.rpk):
        sys.exit('找不到文件：' + args.rpk)
    if not zipfile.is_zipfile(args.rpk):
        sys.exit('不是 zip/rpk 归档：' + args.rpk)

    with zipfile.ZipFile(args.rpk) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        names = [i.filename for i in infos]

        if args.action == 'list':
            for i in infos:
                print('%9d  %s' % (i.file_size, i.filename))
            print('共 %d 个条目，压缩后 %.2f MB' % (len(infos), os.path.getsize(args.rpk) / 1048576.0))

        elif args.action == 'tree':
            dirs = {}
            for n in names:
                parts = n.split('/')
                for d in range(len(parts) - 1):
                    dirs.setdefault('/'.join(parts[:d + 1]) + '/', [0, 0])
                dirs.setdefault(n, [1, 0])
            for i in infos:
                dirs[i.filename][1] = i.file_size
            for k in sorted(dirs):
                depth = k.rstrip('/').count('/')
                if k.endswith('/'):
                    print('%s%s/' % ('  ' * depth, k.rstrip('/').split('/')[-1]))
                else:
                    print('%s%s  (%d B)' % ('  ' * depth, k.split('/')[-1], dirs[k][1]))

        elif args.action == 'cat':
            if not args.target:
                sys.exit('cat 需要包内路径')
            if args.target not in names:
                sys.exit('包内没有：' + args.target)
            data = z.read(args.target)
            try:
                sys.stdout.write(data.decode('utf-8'))
            except UnicodeDecodeError:
                sys.stdout.buffer.write(data)

        elif args.action == 'extract':
            out = args.target or (os.path.splitext(os.path.basename(args.rpk))[0] + '_unpacked')
            only = [s.strip().lower() for s in args.only.split(',') if s.strip()]
            count = 0
            for i in infos:
                rel = safe_name(i.filename)
                if not rel:
                    continue
                if only and not rel.lower().endswith(tuple(only)):
                    continue
                dest = os.path.join(out, rel.replace('/', os.sep))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(i) as src, open(dest, 'wb') as dst:
                    dst.write(src.read())
                count += 1
            print('已解包 %d 个条目 → %s' % (count, os.path.abspath(out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
