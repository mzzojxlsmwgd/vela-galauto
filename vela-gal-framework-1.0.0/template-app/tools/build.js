#!/usr/bin/env node
/**
 * Vela Gal 模板 · 构建包装脚本
 *
 * 1. 先把 ../vela-gal-framework 同步到 src/framework/（框架唯一来源）
 * 2. 构建前静态检查：页面 VM 声明冲突、顶层字面量属性、路由齐全、版本号
 * 3. 清理旧 build/ 与 dist/（避免 aiot 的 safe-delete 超时导致出旧包）
 * 4. 调 aiot-toolkit 构建，并解析 rpk 中央目录核对条目与框架标记
 *
 *   node tools/build.js           # debug 包
 *   node tools/build.js release   # release 包（需要 sign/ 下的证书）
 */
const fs = require('fs')
const path = require('path')
const { spawnSync } = require('child_process')

const proj = path.resolve(__dirname, '..')
const name = path.basename(proj)
const temp = path.resolve(proj, '..', '.temp_' + name)
const mode = process.argv[2] === 'release' ? 'release' : 'build'

function fail(msg) {
  console.error('\n✖ ' + msg)
  process.exit(1)
}

function rmDir(dir) {
  try { fs.rmSync(dir, { recursive: true, force: true }) } catch (e) {}
}

// ---------------------------------------------------------------- 1. 同步框架
const sync = spawnSync(process.execPath, [path.join(__dirname, 'sync-framework.js')], { cwd: proj, stdio: 'inherit' })
if (sync.status !== 0) fail('框架同步失败')

// ---------------------------------------------------------------- 2. 构建前检查
function preflight() {
  const pagesDir = path.join(proj, 'src', 'pages')
  const problems = []
  const warns = []
  if (!fs.existsSync(pagesDir)) fail('缺少 src/pages')

  const walk = (dir) => {
    for (const nm of fs.readdirSync(dir)) {
      const p = path.join(dir, nm)
      if (fs.statSync(p).isDirectory()) { walk(p); continue }
      if (!nm.endsWith('.ux')) continue
      const src = fs.readFileSync(p, 'utf8')
      const m = src.match(/<script>([\s\S]*?)<\/script>/)
      if (!m) continue
      const script = m[1]
      const rel = path.relative(proj, p)
      const vmDecl = []
      const literals = []
      for (const line of script.split(/\r?\n/)) {
        const km = line.match(/^ {2}([A-Za-z_$][\w$]*)\s*:\s*(.*)$/)
        if (!km) continue
        const key = km[1]
        const rest = km[2].trim()
        if (['data', 'public', 'protected', 'private'].includes(key)) vmDecl.push(key)
        else if (/^(\{|\[|null\b|\d|'|"|true\b|false\b)/.test(rest)) literals.push(key)
      }
      if (vmDecl.includes('data') && vmDecl.some((k) => k !== 'data')) {
        problems.push(rel + ' 同时声明了 ' + vmDecl.join(' / ') + '（Vela 运行时禁止 data 与 public/protected/private 共存）')
      }
      if (literals.length) {
        warns.push(rel + ' 顶层字面量属性: ' + literals.join(', ') + '（请在 onInit 里显式赋值）')
      }
    }
  }
  walk(pagesDir)

  const mf = JSON.parse(fs.readFileSync(path.join(proj, 'src', 'manifest.json'), 'utf8'))
  const creditsPath = path.join(proj, 'src', 'common', 'credits.js')
  if (fs.existsSync(creditsPath)) {
    const c = fs.readFileSync(creditsPath, 'utf8')
    if (c.indexOf('模板 v' + mf.versionName) < 0) {
      problems.push('credits.js 的版本号与 manifest.json versionName=' + mf.versionName + ' 不一致')
    }
  }
  const needPages = ['index', 'game', 'saves', 'chapters', 'cg', 'settings', 'about']
  for (const pg of needPages) {
    if (!mf.router || !mf.router.pages || !mf.router.pages['pages/' + pg]) {
      problems.push('manifest.json 缺少路由 pages/' + pg)
    }
    if (!fs.existsSync(path.join(pagesDir, pg, pg + '.ux'))) {
      problems.push('缺少页面 src/pages/' + pg + '/' + pg + '.ux')
    }
  }
  for (const feat of ['system.audio', 'system.storage', 'system.router', 'system.prompt', 'system.brightness', 'system.file']) {
    if (!mf.features || !mf.features.some((f) => f.name === feat)) {
      problems.push('manifest.json 缺少特征 ' + feat)
    }
  }

  // 素材存在性：没有素材时给出明确提示（先跑 assets / voice 或 import）
  for (const rel of ['common/icon.png', 'common/logo.png', 'common/home.png',
    'common/assets.js', 'common/cglist.js', 'common/story/index.txt']) {
    if (!fs.existsSync(path.join(proj, 'src', rel))) {
      problems.push('缺少 ' + rel + '（先跑 npm run assets，或用 tools/import_pack.py 导入内容包）')
    }
  }

  for (const w of warns) console.log('⚠ ' + w)
  if (problems.length) fail('构建前检查未通过：\n  ' + problems.join('\n  '))
  console.log('✔ 构建前检查通过（页面 VM 声明无冲突、路由齐全、版本号一致）\n')
}

preflight()

// 期望的语音条数：从剧本导出（node tools/export_lines.js）
let wantVoice = 0
try {
  const r = spawnSync(process.execPath, [path.join(__dirname, 'export_lines.js')], { cwd: proj, encoding: 'utf8' })
  if (r.status === 0) wantVoice = JSON.parse(r.stdout).length
} catch (e) { wantVoice = 0 }

// ---------------------------------------------------------------- 3. 清理旧产物
rmDir(temp)
rmDir(path.join(proj, 'build'))
rmDir(path.join(proj, 'dist'))

const cli = path.join(proj, 'node_modules', 'aiot-toolkit', 'lib', 'bin.js')
if (!fs.existsSync(cli)) fail('没有安装依赖，先跑 npm install（或确认 node_modules 已链接）')

console.log('▶ aiot ' + mode + ' …\n')
const res = spawnSync(process.execPath, [cli, mode].concat(process.argv.slice(3)), {
  cwd: proj,
  stdio: 'inherit'
})
rmDir(temp)

if (res.status !== 0) {
  console.log('\n（aiot 退出码 ' + res.status + '，通常是临时目录清理失败，若产物存在则忽略）')
}

// ---------------------------------------------------------------- 4. 产物校验
const dist = path.join(proj, 'dist')
if (!fs.existsSync(dist)) fail('没有生成 dist/ 目录')
const rpks = fs.readdirSync(dist).filter((f) => f.endsWith('.rpk'))
if (!rpks.length) fail('dist/ 里没有 .rpk（aiot 可能失败，请检查上方日志）')

const rpk = path.join(dist, rpks.sort().pop())
const size = fs.statSync(rpk).size
console.log('\n▶ 产物: ' + path.relative(proj, rpk))
console.log('  体积: ' + (size / 1048576).toFixed(2) + ' MB')

function zipList(file) {
  const buf = fs.readFileSync(file)
  let eocd = -1
  for (let i = buf.length - 22; i >= 0 && i > buf.length - 70000; i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break }
  }
  if (eocd < 0) return null
  const count = buf.readUInt16LE(eocd + 10)
  let p = buf.readUInt32LE(eocd + 16)
  const names = []
  for (let i = 0; i < count; i++) {
    if (p + 46 > buf.length || buf.readUInt32LE(p) !== 0x02014b50) break
    const nlen = buf.readUInt16LE(p + 28)
    const elen = buf.readUInt16LE(p + 30)
    const clen = buf.readUInt16LE(p + 32)
    names.push(buf.toString('utf8', p + 46, p + 46 + nlen))
    p += 46 + nlen + elen + clen
  }
  return names
}

const list = zipList(rpk)
if (list) {
  const png = list.filter((f) => /\.png$/i.test(f))
  const mp3 = list.filter((f) => /\.mp3$/i.test(f))
  const jpg = list.filter((f) => /\.jpe?g$/i.test(f))
  const pages = list.filter((f) => /^pages\/[^/]+\/[^/]+\.js$/.test(f))
  const cg = list.filter((f) => /common\/img\/cg\/.+\.png$/.test(f))
  const sp = list.filter((f) => /common\/img\/sp\/.+\.png$/.test(f))
  const bg = list.filter((f) => /common\/img\/bg\/.+\.png$/.test(f))
  console.log('  条目: ' + list.length + '  PNG: ' + png.length + '  MP3: ' + mp3.length +
    '  页面: ' + pages.length + '  BG: ' + bg.length + '  立绘: ' + sp.length + '  CG: ' + cg.length)
  if (jpg.length) console.log('  ⚠ 含 JPEG（真机解码不可靠）: ' + jpg.length + ' 个')
  const storyChunks = list.filter((f) => /common\/story\/chunk-\d+\.txt$/.test(f))
  console.log('  剧本块: ' + storyChunks.length)
  const need = ['pages/index/index.js', 'pages/game/game.js', 'pages/saves/saves.js', 'pages/chapters/chapters.js',
    'pages/cg/cg.js', 'pages/settings/settings.js', 'pages/about/about.js',
    'common/icon.png', 'common/logo.png', 'common/home.png', 'common/story/index.txt']
  const miss = need.filter((n) => !list.includes(n))
  if (miss.length) fail('rpk 缺少条目：' + miss.join(', '))
  if (wantVoice && mp3.length !== wantVoice) {
    console.log('  ⚠ 语音 MP3 数量为 ' + mp3.length + '，剧本有语音的台词为 ' + wantVoice + ' 句（缺的句子会静音，可跑 tools/gen_voice.py 或检查内容包 voice/）')
  }

  // 框架模块被 webpack 打进各页面 bundle，不单独成文件；用标记核对它确实进包了
  const buf = fs.readFileSync(rpk)
  const zlib = require('zlib')
  function readEntry(name) {
    for (let i = 0; i < buf.length - 30; i++) {
      if (buf.readUInt32LE(i) !== 0x04034b50) continue
      const method = buf.readUInt16LE(i + 8)
      const csize = buf.readUInt32LE(i + 18)
      const nlen = buf.readUInt16LE(i + 26)
      const elen = buf.readUInt16LE(i + 28)
      if (buf.toString('utf8', i + 30, i + 30 + nlen) !== name) continue
      const start = i + 30 + nlen + elen
      const data = buf.slice(start, start + csize)
      try {
        if (method === 0) return data.toString('utf8')
        if (method === 8) return zlib.inflateRawSync(data).toString('utf8')
      } catch (e) { return '' }
    }
    return ''
  }
  const marks = [
    ['pages/game/game.js', 'createFxController'],
    ['pages/game/game.js', 'createVoiceController'],
    ['pages/settings/settings.js', 'normalizeSettings']
  ]
  for (const [file, mark] of marks) {
    if (readEntry(file).indexOf(mark) < 0) fail(file + ' 里找不到框架标记 ' + mark + '（框架代码未打进包？）')
  }
  console.log('  框架: 已打包进页面 bundle（fx / voice / settings 标记均在包内）')
} else {
  console.log('  （无法解析 rpk 目录，跳过内容校验）')
}

console.log('\n✔ 完成')
