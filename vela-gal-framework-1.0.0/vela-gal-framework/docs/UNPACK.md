# 解包指南（UNPACK）

「解包」在本框架里分两件事：

1. **解包自己打出来的 `.rpk`**——核对产物、学习页面写法、排查「到底有没有打进包里」。
2. **解包 galgame 的原始归档**（Ren'Py 的 `.rpa` / `.rpyc`、KiriKiri 的 `.xp3` 等）——拿到图片、语音与剧本，再整理成内容包导入模板工程（见 [IMPORT.md](IMPORT.md)）。

所有解包工具都在 `vela-gal-framework/tools/unpack/`，**只读原文件、不修改原包**，只依赖 Python 3 标准库（`unrpyc` 也一样），不需要安装任何第三方包。

| 格式 | 工具 | 一句话用法 |
| --- | --- | --- |
| Vela `.rpk`（zip） | `rpk_unpack.py` | `python rpk_unpack.py list app.rpk` |
| Ren'Py `.rpa`（2.0 / 3.0 / 3.2 / 自定义魔数） | `rpa_unpack.py` | `python rpa_unpack.py extract game.rpa out/ --only .png,.ogg` |
| Ren'Py `.rpyc`（编译后的脚本） | `unrpyc/unrpyc.py` | `python unrpyc.py script.rpyc` |
| KiriKiri `.xp3` | `xp3.py` | `python xp3.py extract data.xp3 out/` |

> 合规提醒：只对你合法拥有的内容使用这些工具；解包得到的图片、语音、剧本版权归原作者所有，导入模板工程后**不要对外分发**。

---

## 1. 解包 `.rpk`

`.rpk` 是 zip 归档；页面脚本在包里是 **webpack 打包后的明文 JS**（不是字节码），可以直接看。

```bash
cd vela-gal-framework/tools/unpack

# 列清单（大小 + 路径 + 合计）
python rpk_unpack.py list  ../../gal-framework-debug/dist/com.gal.framework.debug.debug.1.0.0.rpk

# 按目录树看结构
python rpk_unpack.py tree  ../../gal-framework-debug/dist/com.gal.framework.debug.debug.1.0.0.rpk

# 解包（全部，或只解指定后缀）
python rpk_unpack.py extract app.rpk out_dir
python rpk_unpack.py extract app.rpk out_dir --only .js,.json

# 直接看某个条目（比如核对 manifest 或页面里的框架标记）
python rpk_unpack.py cat app.rpk manifest.json
python rpk_unpack.py cat app.rpk pages/game/game.js | grep -o "createFxController" | head -1
```

要点：

- `list` / `tree` / `extract` 都做了路径规范化，包内条目名带 `../` 或绝对路径时会被拒绝写出到 `out_dir` 之外。
- 解包出来的 `pages/*/*.js` 有 150 KB 左右（含 webpack runtime + 框架内联代码），**不是**你 `src/pages/` 里的原始 `.ux`；要改工程请改 `src/` 后重新构建，解包只用于核对。
- 包里会同时出现 `framework/*.js`（`sync-framework` 复制到 `src/framework/` 的副本）和页面 JS 里内联的框架代码；运行时生效的是后者。这是正常现象，见 PITFALLS 第 29 条。
- 没有 Python 也可以用任何 zip 工具（`unzip app.rpk -d out`、7-Zip、`python -m zipfile -e app.rpk out`），`rpk_unpack.py` 只是多了 `tree` / `cat` / `--only` 与路径保护。

---

## 2. 解包 Ren'Py `.rpa`

### 2.1 格式

```
RPA-2.0 <index_offset hex16>\n
RPA-3.0 <index_offset hex16> <key hex8>\n
RPA-3.2 <index_offset hex16> <key hex8>\n
<自定义魔数> <index_offset hex16> <key hex8>\n     # 结构同 3.0，只改了名字，例如 ZiX-12A
```

- `index_offset`：**从文件开头算的绝对偏移**（不是相对数据区），指向 zlib 压缩的 pickle 索引。
- 索引：`{ 文件名: [ (offset, length[, start_bytes]), ... ] }`，一个文件可能由多段组成，要按顺序拼起来。
- RPA-3.x：`offset` 与 `length` 都先和 `key` 做 XOR 才是真值；`start_bytes` 是拼在该段数据**前面**的明文前缀（常见于图片，让文件头看起来像合法 PNG）。
- RPA-2.0：没有 key，条目只有 `(offset, length)` 两元组。
- 数据本身**不压缩**，直接 `seek + read`。

### 2.2 用法

```bash
cd vela-gal-framework/tools/unpack

python rpa_unpack.py list    D:/game/game.rpa               # 按扩展名汇总 + 前 80 个文件
python rpa_unpack.py list    D:/game/game.rpa --filter bg/  # 只列名字含 bg/ 的
python rpa_unpack.py tree    D:/game/game.rpa --depth 2     # 目录树
python rpa_unpack.py verify  D:/game/game.rpa               # 逐条读取并核对长度（找坏包 / 截断）
python rpa_unpack.py extract D:/game/game.rpa D:/out/game --only .png,.ogg,.mp3,.rpyc
python rpa_unpack.py extract D:/game/game.rpa D:/out/game --filter scripts/
```

- 不限定魔数：只要第一行是「3 段、第一段含 `-`、后两段是十六进制」就按 RPA-3.x 处理，所以国 gal 常见的改名包（`ZiX-12A` 等）也能直接开。
- **安全**：索引用 `SafeUnpickler` 反序列化，只放行 `dict / list / tuple / set / frozenset / str / bytes / bytearray / int / float / bool / NoneType / OrderedDict`，并兼容 Python 2 的 `__builtin__.*` 写法；索引里若出现自定义类会直接拒绝，不会执行任意 pickle 指令。
- **路径保护**：条目名里的 `..`、绝对路径、反斜杠都会被规范化或拒绝，不会写出到输出目录之外。
- 退出码：`0` 成功；`1` 参数或格式错误；`2` `verify` 发现校验失败的条目。
- 验证方式：本仓库用一个**自建的合成归档**（自定义魔数 `ZiX-12A` + RPA-2.0 各一个，含 PNG / OGG / RPYC 条目与 `start_bytes` 前缀）测试了 `list / tree / extract / verify`，解出的字节与原文件一致；发行包不附带任何真实游戏归档。

### 2.3 解出来的东西怎么用

| 解出的内容 | 处理 |
| --- | --- |
| `images/`、`bg/`、`cg/`、`sp/` 等 PNG / JPG / WebP | 直接作为内容包源图，交给 `import_pack.py` 缩放 / 量化（PNG / JPG / WebP 都能读；输出一律 PNG 调色板） |
| `audio/`、`voice/` 等 `.ogg` / `.opus` / `.wav` / `.mp3` | 按「语音 id = 文件名（不含扩展名）」放进内容包 `voice/`，`import_pack.py` 统一转码为单声道 22.05 kHz 24 kbps MP3 |
| `scripts/*.rpyc` | 用 `unrpyc` 反编译成 `.rpy`（见下节），人工整理成 `meta.json` 的 `nodes` |
| `*.rpymc` / `*.rpyb` / 字体等 | 与本框架无关，可忽略 |

> `.rpa` 里通常**没有** `.rpy` 明文剧本，只有 `.rpyc`；剧本也可能直接以 `.rpy` 放在游戏目录 `game/` 下（很多游戏两种都有）。先看 `game/` 目录再决定要不要反编译。

---

## 3. 反编译 `.rpyc`

`tools/unpack/unrpyc/` 是上游 [unrpyc](https://github.com/CensoredUsername/unrpyc) v2.0.3（MIT，`unrpyc.py` / `deobfuscate.py` / `decompiler/` 原样收录，文件头保留原版权声明），在之前移植《小小的身影》时用它反编译过 Ren'Py 8 的 `.rpyc`。

```bash
cd vela-gal-framework/tools/unpack/unrpyc

# 反编译单个文件 → 同目录生成 script.rpy
python unrpyc.py D:/out/game/scripts/script.rpyc

# 整个目录（会递归处理目录下所有 .rpyc）
python unrpyc.py D:/out/game/scripts/

# 已存在同名 .rpy 时覆盖
python unrpyc.py -c D:/out/game/scripts/script.rpyc

# 遇到混淆 / 魔改 rpyc：先试更强模式（慢很多）
python unrpyc.py --try-harder D:/out/game/scripts/script.rpyc

# 只要 AST 文本（排查反编译失败时看结构）
python unrpyc.py -d D:/out/game/scripts/script.rpyc
```

- 运行环境：Python 3.8+；脚本会用自己的反序列化器读 rpyc，不需要安装 Ren'Py。
- 输出与输入同名、后缀 `.rpy`；`-c/--clobber` 才覆盖已有文件。
- 失败常见原因：rpyc 被第三方加密（`--try-harder` 仍失败则放弃）、Ren'Py 版本过新（看 `unrpyc.py --version` 与报错里的 magic）、文件其实不是 rpyc（`xxd` 看前 16 字节）。
- 反编译出的 `.rpy` 是 Ren'Py 脚本（`label` / `scene` / `show` / `play` / `menu` / `jump`）。本框架不支持 Ren'Py 语法，需要人工/脚本抽取成「节点图」：

```python
# 一个最小示例：把「一句台词 + 下一句」整理成 meta.json 里的 nodes（按你的 .rpy 实际结构改）
nodes = {}
for i, (who, text) in enumerate(lines):
    key = 'n%d' % (i + 1)
    nodes[key] = {'who': who, 'text': text, 'next': 'n%d' % (i + 2) if i + 1 < len(lines) else 'end'}
nodes['end'] = {'kind': 'end', 'result': '结局'}
```

映射关系：`scene bg xxx` → `bg`；`show 角色 表情` → `sp: { l: '角色:表情' }`；`play` → `vo`（语音 id 对应文件名）；`menu:` → `kind: 'choice'`；`jump` → `next`。详见 [IMPORT.md](IMPORT.md)。

---

## 4. 解包 KiriKiri `.xp3`

`tools/unpack/xp3.py` 读 KiriKiri 的 `.xp3` 归档：magic 11 字节、索引区是一串 `File` chunk，每个条目带 `info`（文件名 / 大小，可能 zlib 压缩）与 `segm`（若干段，`flags & 1` 表示该段 zlib 压缩）。

```bash
cd vela-gal-framework/tools/unpack

python xp3.py list    D:/game/data.xp3              # 列清单
python xp3.py list    D:/game/data.xp3 bg/          # 只列名字含 bg/ 的
python xp3.py info    D:/game/data.xp3              # 归档概要
python xp3.py get     D:/game/data.xp3 bg/a.png D:/out/a.png
python xp3.py extract D:/game/data.xp3 D:/out/xp3   # 全部解包
python xp3.py extract D:/game/data.xp3 D:/out/xp3 image/   # 只解含 image/ 的
```

- 多段文件会按顺序解压拼好再写出。
- 未加密的 xp3 可直接读；若游戏对 xp3 做了加密（索引读出来是乱码 / `info` 解析失败），本工具不处理，需要另外的专门工具。

---

## 5. 其他常见格式

| 内容 | 做法 |
| --- | --- |
| 语音是 `.ogg` / `.opus` / `.wav` / `.flac` / `.m4a` / `.aac` | **不用手动转**：放进内容包 `voice/`，`import_pack.py` 调 ffmpeg 统一转码；手动转码命令：`ffmpeg -y -i in.ogg -ac 1 -ar 22050 -b:a 24k out.mp3` |
| 图片是 `.jpg` / `.webp` / 带透明边的 `.png` | 同上，交给 `import_pack.py` 统一裁切 / 缩放 / 量化 |
| 整张 CG 图集（多张立绘拼在一张图里） | 本框架不做自动切图；用 Pillow 按坐标 `crop` 出单张后再放进 `sprites`（参考 `tools/gen_assets.py` 里的 `make_sprite`） |
| 语音文件名是数字（如 `001.mp3`） | 直接把节点键命名成 `001`，或在节点上写 `vo: '001'`；语音 id 允许任意字符串 |
| 剧本是 `.ks`（KiriKiri）、`.txt` 导出、Excel | 本框架只认「节点图」；写个几十行脚本把「说话人 + 文本 + 指令」转成 `nodes` 即可，没有通用转换器 |

---

## 6. 从解包到可玩：一条最短路径

```bash
# ① 解包
python vela-gal-framework/tools/unpack/rpa_unpack.py extract D:/game/game.rpa D:/out/game --only .png,.jpg,.ogg,.rpyc
python vela-gal-framework/tools/unpack/unrpyc/unrpyc.py D:/out/game/scripts/

# ② 人工整理：挑图 → 写 meta.json（bg / sprites / cg / cgGroups / nodes / who）
#    目录约定见 IMPORT.md：pack/meta.json + pack/images/... + pack/voice/<id>.ogg

# ③ 导入模板工程（自动裁切图片、转码语音、重写 story.js、生成缩略图）
cd template-app
python tools/import_pack.py --pack D:/packs/my_game --dry-run   # 先校验
python tools/import_pack.py --pack D:/packs/my_game

# ④ 版面检查 + 构建
npm run layout
npm run build
# → dist/com.gal.template.debug.1.0.0.rpk
```

`import_pack.py` 的完整字段说明、尺寸规格与校验规则见 [IMPORT.md](IMPORT.md)。
