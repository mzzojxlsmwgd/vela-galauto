#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 TTS 生成调试快应用的测试语音（全部为原创测试句，不含任何 gal 台词）。

- 合成：Microsoft Edge TTS（zh-CN-XiaoyiNeural 小汐 / zh-CN-YunxiNeural 云希）
- 转码：ffmpeg → 单声道 22.05 kHz 24 kbps MP3（与红米手表 6 语音移植同一规格）
- 产物：src/common/voice/t0x.mp3 与 src/common/voice_data.js

用法：
  python tools/gen_voice.py            # 重新合成全部
  python tools/gen_voice.py --keep     # 只重建 voice_data.js（沿用已有 mp3 的时长）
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
DATA_JS = os.path.join(ROOT, 'src', 'common', 'voice_data.js')

DEFAULT_FFMPEG = 'C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'

# id / TTS voice / 显示说话人 / 列表短标题 / 原文（t05 为无语音句）
CLIPS = [
    {'id': 't01', 'voice': 'zh-CN-XiaoyiNeural', 'sp': '小汐', 'short': '欢迎语',
     'text': '欢迎来到框架调试台。闪白、抖动、回退和语音，都可以逐项测试。'},
    {'id': 't02', 'voice': 'zh-CN-XiaoyiNeural', 'sp': '小汐', 'short': '自动播放',
     'text': '这一句用来测试自动播放。语音念完之后，再停留一会儿，才会翻到下一句。'},
    {'id': 't03', 'voice': 'zh-CN-XiaoyiNeural', 'sp': '小汐', 'short': '换声对比 · 小汐',
     'text': '换一个声音，再听一遍同样的台词。'},
    {'id': 't04', 'voice': 'zh-CN-YunxiNeural', 'sp': '云希', 'short': '换声对比 · 云希',
     'text': '换一个声音，再听一遍同样的台词。'},
    {'id': 't05', 'voice': '', 'sp': '旁白', 'short': '无语音句', 'vo': '',
     'text': '（这一句没有语音：上一句应该立刻停下，保持安静。）'},
    {'id': 't06', 'voice': 'zh-CN-XiaoyiNeural', 'sp': '小汐', 'short': '连续点击',
     'text': '连续快速点击时，语音不应该重叠，也不应该卡住。'},
]

AUTO_ORDER = ['t01', 't02', 't03', 't04', 't05', 't06']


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


def build_data_js(durations):
    lines = []
    lines.append('// 由 tools/gen_voice.py 自动生成，请勿手改')
    lines.append('// 测试语音：Microsoft Edge TTS 合成（小汐 zh-CN-XiaoyiNeural / 云希 zh-CN-YunxiNeural），')
    lines.append('// 单声道 22.05 kHz 24 kbps MP3。文本全部为原创测试句，不含任何 gal 台词。')
    lines.append('export const VCLIPS = [')
    for c in CLIPS:
        vo = c.get('vo', c['id'])
        item = {
            'id': c['id'],
            'vo': vo,
            'sp': c['sp'],
            'short': c['short'],
            'text': c['text'],
            'dur': round(durations.get(c['id'], 0.0), 2)
        }
        lines.append('  ' + json.dumps(item, ensure_ascii=False) + ',')
    lines.append(']')
    lines.append('')
    lines.append('// 自动演示顺序（t05 是无语音句，用来验证「无语音句会停掉上一句」）')
    lines.append('export const VOICE_AUTO_ORDER = ' + json.dumps(AUTO_ORDER) + ';')
    lines.append('')
    return '\n'.join(lines)


def main():
    keep = '--keep' in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    ffmpeg = find_ffmpeg()
    durations = {}
    tmp_dir = tempfile.mkdtemp(prefix='gal_tts_')
    try:
        for c in CLIPS:
            dst = os.path.join(OUT_DIR, c['id'] + '.mp3')
            if not c['voice']:
                durations[c['id']] = 0.0
                continue
            if not keep:
                raw = os.path.join(tmp_dir, c['id'] + '_raw.mp3')
                asyncio.run(synth(c['text'], c['voice'], raw))
                transcode(ffmpeg, raw, dst)
            if not os.path.exists(dst):
                raise SystemExit('缺少语音文件：' + dst)
            durations[c['id']] = probe_duration(ffmpeg, dst)
            print('  %s  %s  %.2fs  %d B' % (c['id'], c['sp'], durations[c['id']], os.path.getsize(dst)))
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    with io.open(DATA_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(build_data_js(durations))
    total = sum(os.path.getsize(os.path.join(OUT_DIR, f)) for f in os.listdir(OUT_DIR) if f.endswith('.mp3'))
    print('✔ TTS 语音完成：%d 条，共 %.1f KB → %s' % (
        len([c for c in CLIPS if c['voice']]), total / 1024.0, os.path.relpath(DATA_JS, ROOT)))


if __name__ == '__main__':
    main()
