# AI 复现清单（AI_REPRODUCE）

给另一个 AI（或第一次接手的人）的**可执行复现步骤**：从发行包出发，一步步重建全部产物，并给出每一步「应该看到什么」的机器可判定标准。按顺序照做即可，不需要读源码。

- 发行包根目录：`vela-gal-framework-1.0.0/`（下文命令都在这里执行）。
- 所有路径含空格时加引号；Windows 用 Git Bash 或 PowerShell 均可（示例用 bash 语法）。
- `python` 指**装了 Pillow 与 edge-tts 的那个解释器**（本机是 `C:/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe`；系统默认的 3.13 没装依赖，见 PITFALLS #23）。
- 详细原理见 [BUILD.md](BUILD.md) / [UNPACK.md](UNPACK.md) / [IMPORT.md](IMPORT.md) / [PITFALLS.md](PITFALLS.md)，本文只给步骤与验收值。

---

## 0. 环境自检

```bash
node -v                 # 期望 v18+（实测 v22.23.4）
python -c "import PIL, edge_tts; print('py deps ok')"
ffmpeg -version | head -1   # 没有就 export FFMPEG=<ffmpeg 路径>
```

| 检查 | 不满足时 |
| --- | --- |
| `node -v` < 18 | 升级 Node（需要 `node --test`） |
| `import PIL` 失败 | `python -m pip install pillow`，或换用装了依赖的解释器 |
| `import edge_tts` 失败 | `python -m pip install edge-tts`（只有 `gen_voice.py` 需要；可改用 `--keep` 或跳过语音） |
| 找不到 ffmpeg | `export FFMPEG="C:/路径/ffmpeg.exe"`（`gen_voice.py` 与 `import_pack.py` 都认这个变量） |

---

## 1. 核对发行包完整性

```bash
sha256sum -c MANIFEST.sha256 2>&1 | grep -v ': OK$' ; echo "exit=$?"   # 没有输出 = 全部一致
# 发行包必须零二进制素材（应为空）
find vela-gal-framework gal-framework-debug template-app -type f \
  \( -name '*.png' -o -name '*.jpg' -o -name '*.mp3' -o -name '*.ogg' -o -name '*.wav' -o -name '*.rpk' \) | head
```

**期望**：校验全部 OK；`find` 无输出。若 `find` 列出了文件，说明拿到的是「已生成素材」的工作副本而不是发行包——先删掉这些文件（或从干净副本开始）再继续。

---

## 2. 框架单元测试（不依赖平台）

```bash
cd vela-gal-framework && node --test test/*.test.js 2>&1 | tail -8 && cd ..
```

**期望**：`# tests 46` / `# pass 46` / `# fail 0`。

---

## 3. 构建调试快应用 `gal-framework-debug`

```bash
cd gal-framework-debug
npm install                     # 装 aiot-toolkit 2.0.5（已有 node_modules 可跳过）
node tools/sync-framework.js --check     # ✔ src/framework 与 vela-gal-framework@1.0.0 一致（14 个模块）
python tools/gen_assets.py               # ✔ 占位图片完成：21 张 PNG（约 0.2 MB）
python tools/gen_voice.py                # ✔ 语音完成：5 条（t01..t04, t06）→ src/common/voice_data.js
python tools/check_layout_w6.py          # 7 页：致命/高 0，圆角警告 0；末尾 14 条 r=112 INFO 不算失败
npm run build                            # 或 node tools/build.js
cd ..
```

**期望输出（关键行）**：

```
▶ 产物: dist\com.gal.framework.debug.debug.1.0.0.rpk
  体积: 0.39 MB
  条目: 56  PNG: 21  MP3: 5  页面: 7  CG: 9
  框架: 已打包进页面 bundle（... 标记均在包内）
✔ 完成
```

- `条目: 56` 是 zip 条目总数（39 文件 + 17 目录），`rpk_unpack.py list` 只数文件会显示 39，两者不矛盾。
- 若 aiot 报 `Migrate temporary project EPERM`：重跑 `npm run build`（PITFALLS #22）。
- 若 `gen_voice.py` 因网络失败：确认网络后重跑；或至少确认 5 个 mp3 存在。

---

## 4. 构建模板工程（占位示例路径）

模板的界面与阅读引擎是在个人私下移植实验中整理出的 7 个页面（`index / game / saves / chapters / cg / settings / about`），只叠加了框架的闪白 / 抖动 / 语音。

```bash
cd template-app
npm install
node tools/sync-framework.js --check     # 14 个模块一致
python tools/gen_assets.py               # ✔ 占位图片完成：9 张 PNG，共 29.9 KB；✔ 示例剧本完成：12 个节点，1 个分块
python tools/gen_voice.py                # ✔ 语音完成：5 条（v0..v4），共 38.3 KB
python tools/check_story.py              # 剧本检查：错误 0，警告 0，✔ 通过
python tools/check_layout_w6.py          # 7 页：致命/高 0，圆角警告 0
npm run build
cd ..
```

**期望输出**：

```
# check_story.py
剧本：Gal 模板
节点：12（e=2 j=2 o=1 s=7）  分块：1  入口：0  真结局：10
章节：2 ['序章', '终章']
图片：5（bg=2 cg=2 sp=1）  立绘使用：1/1  语音节点：5
说话人：2 种，带名台词 6/7（86%）  旁白×4、主角×2
合计：错误 0，警告 0
✔ 通过：剧本结构、跳转、章节、素材下标检查通过
# build
▶ 产物: dist\com.gal.template.debug.1.0.0.rpk
  体积: 0.13 MB
  条目: 47  PNG: 9  MP3: 5  页面: 7  BG: 2  立绘: 1  CG: 2
  剧本块: 1
  框架: 已打包进页面 bundle（fx / voice / settings 标记均在包内）
✔ 完成
```

> 也可以直接 `npm run check`（sync:check + check:story + layout + build）。
> 示例剧本：`0` 旁白 → `1` 旁白 + 闪白 → `2` 主角 + 抖动 + 语音 → `3` 主角 + CG → `4` 旁白切背景 → `5` 选项（好结局 / 坏结局）→ `6/8` 结局句 → `10/11` 两个 `e` 节点（`trueEnd=10`）。

---

## 5. 构建模板工程（导入内容包路径）

用第 4 步生成的 `template-app/src/common/voice/v0.mp3` 当语音源，脚本生成一个**合成内容包**（原创图片 + 合成语音 + 9 个节点），再导入模板工程。

### 5.1 生成合成内容包

```bash
mkdir -p /c/tmp/pack_test/images/bg /c/tmp/pack_test/images/sp /c/tmp/pack_test/images/cg /c/tmp/pack_test/voice
cd /c/tmp/pack_test
python - <<'PY'
from PIL import Image, ImageDraw
import random, os
random.seed(7)

def g(w, h, c1, c2, name):
    im = Image.new('RGB', (w, h), c1); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    for _ in range(60):
        x = random.randint(0, w - 1); y = random.randint(0, h - 1)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
    im.save(name)

g(800, 600, (120, 60, 70), (20, 10, 20), 'images/bg/a.jpg')      # 背景 1（4:3，测试 cover 裁切）
g(432, 514, (10, 30, 60), (2, 4, 12), 'images/bg/b.png')         # 背景 2
g(1280, 720, (40, 70, 130), (8, 10, 30), 'images/cg/c1.png')     # CG 1
g(1024, 640, (140, 90, 40), (30, 10, 20), 'images/cg/c2.jpg')    # CG 2（JPEG 输入，输出会转 PNG）
g(600, 800, (30, 60, 50), (5, 10, 10), 'images/title.jpg')       # 标题底图
for idx in (0, 1):                                               # 立绘：带透明边，测试自动裁边 + 底部对齐
    im = Image.new('RGBA', (400, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([120, 80, 280, 240], fill=(255, 220, 200, 255))
    d.rounded_rectangle([90, 260, 310, 690], radius=40, fill=(80 + idx * 40, 120, 200, 255))
    im.save('images/sp/hero_%d.png' % idx)
lg = Image.new('RGBA', (500, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(lg)
d.rounded_rectangle([4, 4, 495, 155], radius=30, fill=(30, 40, 80, 255)); d.text((120, 50), 'TEST GAME', fill=(255, 255, 255, 255)); lg.save('images/logo.png')
ic = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(ic)
d.ellipse([20, 20, 236, 236], fill=(200, 80, 130, 255)); d.text((100, 100), 'T', fill=(255, 255, 255, 255)); ic.save('images/icon.png')
print('images ok')
PY
# 语音源：一条 mp3 + wav/ogg 各一（测试多格式转码），节点 1..4 用，7/8 复用 3/4
cp "/c/Users/Administrator/WorkBuddy AI/watchgal/template-app/src/common/voice/v0.mp3" voice/1.mp3
ffmpeg -y -loglevel error -i voice/1.mp3 voice/2.wav
ffmpeg -y -loglevel error -i voice/1.mp3 -c:a libvorbis voice/3.ogg
ffmpeg -y -loglevel error -i voice/1.mp3 -c:a libvorbis voice/4.ogg
cp voice/3.ogg voice/7.ogg && cp voice/4.ogg voice/8.ogg
cat > meta.json <<'JSON'
{
  "title": "导入测试",
  "start": "1",
  "bg": { "room": "images/bg/a.jpg", "night": "images/bg/b.png" },
  "sprites": { "h": { "name": "主角", "expr": { "normal": "images/sp/hero_0.png", "smile": "images/sp/hero_1.png" } } },
  "cg": { "c1": "images/cg/c1.png", "c2": "images/cg/c2.jpg" },
  "cgGroups": [
    { "n": "第一组", "im": ["c1"] },
    { "n": "第二组", "th": "images/cg/c2.jpg", "im": ["c2"] }
  ],
  "titleBg": "images/title.jpg",
  "logo": "images/logo.png",
  "icon": "images/icon.png",
  "nodes": {
    "1": { "text": "第一句：导入测试。", "next": "2" },
    "2": { "text": "第二句：闪白。", "fx": "flash", "next": "3" },
    "3": { "who": "主角", "bg": "room", "sp": { "l": "h:normal" }, "text": "第三句：抖动加语音。", "fx": { "kind": "shake", "axis": "xy", "amplitude": 5, "frameMs": 28 }, "next": "4" },
    "4": { "who": "主角", "sp": { "l": "h:smile" }, "cg": "c1", "text": "第四句：显示 CG。", "next": "5" },
    "5": { "vo": "", "bg": "night", "cg": "c2", "sp": { "l": null }, "text": "第五句：无语音句。", "next": "6" },
    "6": { "kind": "choice", "options": [ { "x": "好结局", "g": "7" }, { "x": "坏结局", "g": "8" } ] },
    "7": { "cg": null, "text": "好结局。", "next": "end" },
    "8": { "cg": null, "text": "坏结局。", "next": "end" },
    "end": { "kind": "end", "result": "测试结局" }
  }
}
JSON
cd -
```

（`cp` 那一行的路径按你的实际发行包位置替换。）

### 5.2 导入并构建

```bash
cd template-app
python tools/import_pack.py --pack /c/tmp/pack_test --dry-run
python tools/import_pack.py --pack /c/tmp/pack_test
python tools/check_story.py
python tools/check_layout_w6.py
npm run build
cd ..
```

**期望输出**：

```
# dry-run / 正式导入前几行
  标题: 导入测试 / 起始节点: 1 / 节点: 9
  背景: 2  立绘: 1  表情: 2  CG: 2  分组: 2
  需要语音: 6 条，找到源文件 6 条
# 正式导入
✔ 导入完成：10 个节点 / 1 个分块，18 个素材（PNG/MP3），共 0.09 MB
  下一步: npm run layout && npm run build
# check_story.py：节点 10（e=1 j=2 o=1 s=6）… 合计：错误 0，警告 0 / ✔ 通过
# layout：7 页，致命/高 0，圆角警告 0
# build
  条目: 51  PNG: 12  MP3: 6  页面: 7  BG: 2  立绘: 2  CG: 2
  剧本块: 1
  体积: 0.15 MB
✔ 完成
```

导入后自检（可选）：

```bash
cat src/common/story/index.txt
# 期望：{"ver":1,"title":"导入测试","nodeCount":10,"chunkSize":128,"entry":0,"trueEnd":9,
#        "chapters":[{"id":"ch1","title":"正篇","start":0}],
#        "chunks":[{"file":"/common/story/chunk-000.txt","start":0,"count":10}]}
cat src/common/story/chunk-000.txt
# 期望 10 条：0 旁白 vo1 → 1 闪白 vo2 → 2 主角 bg0 cs[l:2] shake(xy,5,28) vo3 → 3 cg4 cs[l:3] vo4
#   → 4 bg1 cg5 cs[]（无 vo）→ 5 选项 {好结局 j6 / 坏结局 j8} → 6 好结局 vo7 → 7 j9 → 8 坏结局 vo8 → 9 e
ls src/common/img/bg src/common/img/sp src/common/img/cg src/common/img/t src/common/voice
# bg: bg_night.png bg_room.png（432×514）
# sp: sp_h_normal.png sp_h_smile.png（432×514 RGBA）
# cg: cg_c1.png cg_c2.png（960×540）；t: g1.png th_c1.png th_c2.png（120×68）；voice: 1 2 3 4 7 8.mp3
```

**恢复模板到「占位示例」状态**（交回发行包形态前）：删掉 `src/common/img`、`src/common/voice`，重新跑 `python tools/gen_assets.py && python tools/gen_voice.py`（会重建 9 张占位 PNG、示例剧本、5 条 MP3 与 `assets.js` / `cglist.js`），删掉 `build/`、`dist/`、`node_modules/`；`manifest.json` 若为演示改过包名，改回 `com.gal.template` / `Gal 模板`。

---

## 6. 解包工具自检

```bash
PY=python
R=vela-gal-framework/tools/unpack

# ① rpk 解包：对第 3 步产物
$PY $R/rpk_unpack.py list    gal-framework-debug/dist/com.gal.framework.debug.debug.1.0.0.rpk | tail -2
$PY $R/rpk_unpack.py cat     gal-framework-debug/dist/com.gal.framework.debug.debug.1.0.0.rpk pages/flash/flash.js | grep -c createFxController
$PY $R/rpk_unpack.py extract gal-framework-debug/dist/com.gal.framework.debug.debug.1.0.0.rpk /c/tmp/rpk_out --only .js,.json

# ② RPA 解包：自建合成归档（自定义魔数 + RPA-2.0）
mkdir -p /c/tmp/rpa_test && cd /c/tmp/rpa_test && $PY - <<'PY'
import pickle, zlib
def build(path, magic, key, files, version3=True):
    header = ('%s %016x %08x\n' % (magic, 0, key)).encode() if version3 else ('%s %016x\n' % (magic, 0)).encode()
    base = len(header); data = bytearray(); idx = {}
    for name, content in files.items():
        off = base + len(data); data += content
        idx[name] = [(off ^ key, len(content) ^ key, b'')] if version3 else [(off, len(content))]
    comp = zlib.compress(pickle.dumps(idx, protocol=2))
    header = ('%s %016x %08x\n' % (magic, base + len(data), key)).encode() if version3 else ('%s %016x\n' % (magic, base + len(data))).encode()
    assert len(header) == base
    open(path, 'wb').write(header + bytes(data) + comp)
build('custom.rpa', 'ZiX-12A', 0x42424242, {'images/bg/room.png': b'PNGDATA'*100, 'audio/voice/v1.ogg': b'OGGDATA'*50, 'scripts/a.rpyc': b'RPC'*30}, True)
build('rpa2.rpa', 'RPA-2.0', 0, {'images/a.png': b'AAA'*40, 'b.txt': b'hello'}, False)
PY
cd -
$PY $R/rpa_unpack.py list    /c/tmp/rpa_test/custom.rpa
$PY $R/rpa_unpack.py verify  /c/tmp/rpa_test/custom.rpa
$PY $R/rpa_unpack.py extract /c/tmp/rpa_test/custom.rpa /c/tmp/rpa_test/out --only .png,.ogg
$PY $R/rpa_unpack.py extract /c/tmp/rpa_test/rpa2.rpa /c/tmp/rpa_test/out2
```

**期望**（实测输出）：

```
共 39 个条目，压缩后 0.39 MB                 # rpk list 末行
5                                           # grep -c createFxController
已解包 11 个条目 → C://tmp//rpk_out             # 7 个页面 JS + app.js + manifest.json + manifest-watch.json + META-INF/build.txt
ZiX-12A · 版本 3.x(custom) · 密钥 0x42424242 · 条目 3 · 合计 1.1 KB   # rpa list 首行（随后是按扩展名汇总表）
校验 3 个条目，失败 0                         # rpa verify
✔ 解包 2 个文件 / 1.0 KB → C://tmp//rpa_test//out
✔ 解包 2 个文件 / 125 B → C://tmp//rpa_test//out2
```

再核对解出的字节（Windows 的 Python 不认 `/c/tmp`，要用 `C:/tmp`）：

```bash
python -c "
import io
a=io.open('C:/tmp/rpa_test/out/images/bg/room.png','rb').read()
b=io.open('C:/tmp/rpa_test/out/audio/voice/v1.ogg','rb').read()
c=io.open('C:/tmp/rpa_test/out2/b.txt','rb').read()
print('png', a==b'PNGDATA'*100, 'ogg', b==b'OGGDATA'*50, 'txt', c==b'hello')
"
# 期望：png True ogg True txt True
```

（`xp3.py` 与 `unrpyc` 需要真实归档才能验证，发行包不含样本；用法见 [UNPACK.md](UNPACK.md)。）

---

## 7. 总验收清单

| # | 检查项 | 通过标准 |
| --- | --- | --- |
| 1 | 发行包零二进制素材 | `find ... -name '*.png' -o -name '*.mp3' ...` 无输出 |
| 2 | `MANIFEST.sha256` | `sha256sum -c` 全部 OK |
| 3 | 框架单测 | 46 tests / 46 pass / 0 fail |
| 4 | 调试台 sync:check | 14 个模块一致 |
| 5 | 调试台构建 | 0.39 MB，56 条目（21 PNG / 5 MP3 / 7 页面 / 9 CG），框架标记在包内，`✔ 完成` |
| 6 | 模板（占位）构建 | 0.13 MB，47 条目（9 PNG / 5 MP3 / 7 页面 / 1 剧本块），`✔ 完成` |
| 7 | 模板导入合成包 | `10 个节点 / 1 个分块，18 个素材 0.09 MB`，layout 0 警告，51 条目（12 PNG / 6 MP3 / 7 页面），`✔ 完成` |
| 8 | rpk 解包 | `共 39 个条目`，`cat` 能读到 `createFxController` |
| 9 | RPA 解包 | 自定义魔数与 RPA-2.0 均能 list / verify / extract，字节一致 |
| 10 | 版面检查 | 所有页面 `致命/高 0，圆角警告 0`（模板 7 页、调试台 7 页） |
| 11 | 剧本检查（占位 / 导入） | `check_story.py` 两次都 `错误 0，警告 0`、`✔ 通过` |
| 12 | 真机未验证边界 | 最终汇报里明确列出 PITFALLS #43 的未验证项 |

---

## 8. 给 AI 的硬约束（违反会直接坏）

1. **不要**给任何 `package.json` 加 `"type": "module"`（`tools/*.js` 是 CommonJS）；模板新版 `export_lines.js` 直接读 `story/*.txt`，不再有 ESM 警告。
2. **不要**手改 `src/framework/`（由 `sync-framework.js` / `install.js` 覆盖）；改 `vela-gal-framework/src/`。
3. 构建前**必须**清 `build/` 与 `dist/`（`tools/build.js` 已内置；手动调 `aiot` 时要自己删）。
4. 用装了 `Pillow` / `edge-tts` 的 Python；ffmpeg 用 `FFMPEG` 环境变量指定。
5. 页面状态只用 `protected`，字面量初值在 `onInit` 赋值；`<list-item>` 带 `type="default"`；`<image>` 带 `object-fit`；不写 CSS `animation/transform`。
6. 改 `.ux` 后必须重跑 `python tools/check_layout_w6.py`，要求 `致命/高 0，圆角警告 0`。
7. `rpk` 条目数有两种口径：zip 条目（含目录项，`build.js` 打印的「条目」）与文件数（`rpk_unpack.py list` 的「共 N 个条目」）；对比数字时先确认口径。
8. 发行包里**不得**出现任何 PNG / JPG / MP3 / OGG / WAV / RPK；素材只能由 `gen_assets.py`、`gen_voice.py` 生成或由用户提供的内容包导入。
9. 导入的素材版权归原作者；不要随包分发、不要上传。
10. 真机行为（音频回调、白幕 opacity、逐帧位移手感、空闲隐藏、圆角实机效果）**未实测**，对外表述时保持诚实，列在「待真机验证」里（见 PITFALLS #43）。
11. 每次导入内容包（或换剧本）后**必须**跑 `python tools/check_story.py`，要求 `错误 0`；占位示例与合成示例包应为 `错误 0，警告 0`。错误非 0 不许构建发布。
12. 自己写外部引擎转换器（宴 / Utage、Ren'Py、KiriKiri 等）时，**不要**把资源拍平成字符串流再靠固定窗口猜字段边界；跳转标签未解析必须抛错，**禁止** `labels.get(lab, end_key)` 这类默认落到结局的写法。
13. 章节必须来自原作真实标签 / 章节表；**禁止**按节点数均分、**禁止**拿背景图名当章节标题（见 PITFALLS #54）。
14. 说话人优先取结构化字段或语音文件名真值；角色别名（如平假名 / 片假名写法不一致）必须归一化；`CharacterOff` 等退场命令必须清空立绘槽位（见 PITFALLS #50–#52）。
15. 标题图、logo、`about` 文案生成后要肉眼看一遍：文字不超画布、`ABOUT_SUB` 版本号与 `manifest.versionName` 一致、模板通用文案要改成作品文案（见 PITFALLS #55）。

---

## 9. 移植现成作品（宴 / Utage、Ren'Py、KiriKiri 等）的额外规则

做「把一部现成作品搬上手表」这类任务时，除上面的复现清单外，再按本节执行；完整案例见 `PITFALLS.md` 第 49–57 条。

**1. 先确认数据源的结构，再写转换器**
- 不要一上来就 `walk_strings()` 拍平字符串流。优先解析引擎自己的结构化数据：
  - 宴（Utage）：Unity 序列化对象里的 `AdvCommand` 记录，每条命令的字段（角色名 / 表情 / 文本 / 语音 / 窗口类型 / 标签）边界是确定的；
  - Ren'Py：`.rpyc` 反编译后的语句树；KiriKiri：`.ks` 脚本；
  - 只有实在拿不到结构时，才退回到「字符串流 + 规则」的启发式，并且**必须**用下面的真值校验兜底。
- 转换器输出内容包前，先打印 `assets_manifest.json`（标签表、跳转表、选项表、说话人统计），对照原作文本抽查。

**2. 跳转 / 标签 / 章节**
- 标签定义与引用成对出现：每个 `Jump` 的目标标签都必须能在 `labels` 里找到；**找不到就抛错退出**，不要默认指向最后一个节点。
- 标签前可能有 `//` 注释、标签后可能紧跟 `Jump`（标签 = 跳到别处）；这两种都要处理（PITFALLS #49）。
- 章节用原作的真实标签 / 章节表（形如 `*01`…`*17`），不要均分节点，不要用背景名当标题（PITFALLS #54）。

**3. 说话人 / 表情 / 语音 / 立绘**
- 说话人：有语音的句子直接用语音文件名前缀（如 `01_xxx/…`、`02_yyy/…`，先建前缀→角色表）做真值；无语音时只认 `[角色名, <Off>, 日文]` 或 `[角色名, 日文]`，其余按旁白（PITFALLS #50）。
- 角色别名归一化：`ねこ` / `ねこ大` → `ネコ`，`？？？` / `<路人称呼>` / `<职业称呼>` 这类 mob 名单独建表；查立绘表前统一归一化（PITFALLS #51）。
- `CharacterOff`（清空全部角色）与 `[角色, <Off>]`（清单个角色）都要处理；`<Character=…大>` 之类的大立绘变体要么映射、要么明确不支持（PITFALLS #52）。
- 缺译文（下一个 token 是命令名 / 角色名 / `*标签`）时跳过该条并记日志，不要生成垃圾台词（PITFALLS #53）。
- 语音：`--with-voice` 要么全量按章接入并检查文件存在，要么在 README / 关于页明确写「无语音」，不要让设置里的开关空转（PITFALLS #56）。

**4. 导入后验收（缺一不可）**
```bash
cd template-app
python tools/import_pack.py --pack <你的包> --dry-run
python tools/import_pack.py --pack <你的包>
python tools/check_story.py          # 错误必须 0；下面 5 类警告必须为 0
python tools/check_layout_w6.py
npm run build
```
`check_story.py` 必须为 0 的 5 类警告：长距离跳结局、章节近似等距 / 标题像背景名、带名台词 < 35%、整组立绘未使用、立绘长期不清空。
另外**人工抽查**：开头 5 句、每个选项的两三条分支、结局前 10 句，对照原剧本确认说话人、表情、CG、语音都对得上；标题页截图看一眼 logo 有没有被裁。

**5. 汇报时要说清楚**
- 剧本检查输出（节点 / 分块 / 章节 / 带名台词比例 / 立绘使用）；
- 哪些能力没接（语音、大立绘、视频过场等）；
- 哪些只是静态校验通过、真机还没验证（PITFALLS #43）。
