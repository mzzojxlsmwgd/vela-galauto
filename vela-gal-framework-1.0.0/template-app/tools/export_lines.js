#!/usr/bin/env node
// 从 src/common/story/（index.txt + chunk-*.txt）导出需要配音的台词（JSON 数组到 stdout）。
// 供 tools/gen_voice.py 合成语音、tools/build.js 核对 MP3 条数使用。
//   node tools/export_lines.js
//
// 语音 id 规则（与 pages/game/game.ux 的 voiceId 一致）：
//   节点上的 vo 字段就是语音 id（/common/voice/<vo>.mp3）；没有 vo 或 vo 为空则不配音。
const fs = require('fs')
const path = require('path')

const storyDir = path.join(__dirname, '..', 'src', 'common', 'story')

try {
  const idx = JSON.parse(fs.readFileSync(path.join(storyDir, 'index.txt'), 'utf8'))
  const chunks = idx.chunks || []
  const out = []
  const seen = {}
  for (const c of chunks) {
    const file = path.join(storyDir, path.basename(c.file || ''))
    if (!fs.existsSync(file)) continue
    const nodes = JSON.parse(fs.readFileSync(file, 'utf8'))
    for (const n of nodes) {
      if (!n || n.t !== 's') continue
      const id = n.vo ? String(n.vo) : ''
      if (!id || seen[id]) continue
      seen[id] = 1
      out.push({ id: id, who: n.n || '', text: n.x || '' })
    }
  }
  process.stdout.write(JSON.stringify(out))
} catch (e) {
  console.error('导出剧本台词失败: ' + (e && e.message ? e.message : e))
  process.exit(1)
}
