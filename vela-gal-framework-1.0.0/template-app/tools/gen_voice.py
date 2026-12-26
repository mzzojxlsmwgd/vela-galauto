#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 TTS 生成模板示例语音（文本来自 src/common/story/，全部为原创演示句）。

- 台词来源：node tools/export_lines.js（节点上的 vo 字段即语音 id）
- 合成：Microsoft Edge TTS；说话人 → 音色见 VOICES，未配置的说话人用 DEFAULT_VOICE
- 转码：ffmpeg → 单声道 22.05 kHz 24 kbps MP3（与红米手表 6 语音移植同一规格）
- 产物：src/common/voice/<id>.mp3

用法：
  python tools/gen_voice.py            # 重新合成全部
  python tools/gen_voice.py --keep     # 不重新合成，只统计已有 mp3
  python tools/gen_voice.py v0 v2      # 只重做指定 id（其余保留）
依赖：pip install edge-tts；ffmpeg（可用环境变量 FFMPEG 指定）
"""
import asyncio
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'src', 'common', 'voice')

DEFAULT_FFMPEG = 'C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'

# 说话人 → Edge TTS 音色（按需增删；没列出的说话人用 DEFAULT_VOICE）
VOICES = {
    '': 'zh-CN-XiaoxiaoNeural',
    '旁白': 'zh-CN-XiaoxiaoNeural',
    '主角': 'zh-CN-YunxiNeural'
}
DEFAULT_VOICE = 'zh-CN-XiaoxiaoNeural'


def load_lines():
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'export_lines.js')],
                       cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    if r.returncode != 0:
        raise SystemExit('导出剧本台词失败：' + r.stderr.strip())
    return json.loads(r.stdout)


def find_ffmpeg():
    env = os.environ.get('FFMPEG')
    if env and os.path.exists(env):
        return env
    w = shutil.which('ffmpeg')
    if w:
        return w
    if os.path.exists(DEFAULT_FFMPEG):
        return DEFAULT_FFMPEG
    raise SystemExit('找不到 ffmpeg：请设置环境变量 FFMPEG 或安装到 PATH')


def probe_duration(ffmpeg, path):
    p = subprocess.run([ffmpeg, '-i', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def synth(text, voice, out_mp3):
    import edge_tts
    last = None
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(text, voice)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                return
            last = RuntimeError('empty audio')
        except Exception as e:  # 网络偶发失败重试
            last = e
            await asyncio.sleep(1.2)
    raise RuntimeError('edge-tts 合成失败: %s' % last)


def transcode(ffmpeg, src, dst):
    cmd = [ffmpeg, '-y', '-loglevel', 'error', '-i', src, '-ac', '1', '-ar', '22050', '-b:a', '24k', dst]
    subprocess.run(cmd, check=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    keep = '--keep' in sys.argv
    only = set(args)
    lines = load_lines()
    os.makedirs(OUT_DIR, exist_ok=True)
    ffmpeg = find_ffmpeg()
    durations = {}
    tmp_dir = tempfile.mkdtemp(prefix='gal_template_tts_')
    try:
        for l in lines:
            nid = l['id']
            dst = os.path.join(OUT_DIR, nid + '.mp3')
            if not keep and (not only or nid in only):
                raw = os.path.join(tmp_dir, nid + '_raw.mp3')
                voice = VOICES.get(l['who'], DEFAULT_VOICE)
                asyncio.run(synth(l['text'], voice, raw))
                transcode(ffmpeg, raw, dst)
            if not os.path.exists(dst):
                raise SystemExit('缺少语音文件：' + dst + '（请跑 python tools/gen_voice.py）')
            durations[nid] = probe_duration(ffmpeg, dst)
            print('  %-4s %-4s %6.2fs  %6d B  %s' % (nid, l['who'] or '旁白', durations[nid], os.path.getsize(dst), l['text']))
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    valid = set(l['id'] + '.mp3' for l in lines)
    for fn in os.listdir(OUT_DIR):
        if fn.endswith('.mp3') and fn not in valid:
            os.remove(os.path.join(OUT_DIR, fn))
            print('  - 删除旧语音 ' + fn)

    total = sum(os.path.getsize(os.path.join(OUT_DIR, f)) for f in os.listdir(OUT_DIR) if f.endswith('.mp3'))
    print('✔ 语音完成：%d 条，共 %.1f KB → src\\common\\voice' % (len(lines), total / 1024.0))


if __name__ == '__main__':
    main()
