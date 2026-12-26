#!/usr/bin/env node
/**
 * 把 ../vela-gal-framework 的源码同步到 src/framework/。
 * 调试工程只通过这个脚本更新框架，不手改 src/framework 里的文件。
 *
 *   node tools/sync-framework.js          同步
 *   node tools/sync-framework.js --check  只核对是否一致（不一致退出码 1）
 */
const fs = require('fs')
const path = require('path')
const { spawnSync } = require('child_process')

const proj = path.resolve(__dirname, '..')
const fw = path.resolve(proj, '..', 'vela-gal-framework')
const dest = path.join(proj, 'src', 'framework')
const checkOnly = process.argv.includes('--check')

if (!fs.existsSync(path.join(fw, 'tools', 'install.js'))) {
  console.error('✖ 找不到框架目录：' + fw)
  process.exit(1)
}

const pkg = JSON.parse(fs.readFileSync(path.join(fw, 'package.json'), 'utf8'))

function listFiles(dir, base) {
  const out = []
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name)
    const rel = base ? base + '/' + name : name
    if (fs.statSync(p).isDirectory()) out.push(...listFiles(p, rel))
    else if (name.endsWith('.js')) out.push(rel)
  }
  return out.sort()
}

if (checkOnly) {
  const want = listFiles(path.join(fw, 'src'), '')
  const diffs = []
  for (const rel of want) {
    const a = path.join(fw, 'src', rel)
    const b = path.join(dest, rel)
    if (!fs.existsSync(b)) { diffs.push('缺少 ' + rel); continue }
    if (!fs.readFileSync(a).equals(fs.readFileSync(b))) diffs.push('内容不同 ' + rel)
  }
  const manifest = path.join(dest, 'manifest.json')
  if (!fs.existsSync(manifest)) diffs.push('缺少 manifest.json')
  else {
    const m = JSON.parse(fs.readFileSync(manifest, 'utf8'))
    if (m.version !== pkg.version) diffs.push('版本不同：装的是 ' + m.version + '，当前是 ' + pkg.version)
  }
  if (diffs.length) {
    console.error('✖ src/framework 与框架源码不一致：\n  ' + diffs.join('\n  ') + '\n  请运行 node tools/sync-framework.js')
    process.exit(1)
  }
  console.log('✔ src/framework 与 ' + pkg.name + '@' + pkg.version + ' 一致（' + want.length + ' 个模块）')
  process.exit(0)
}

const res = spawnSync(process.execPath, [path.join(fw, 'tools', 'install.js'), proj, '--quiet'], { stdio: 'inherit' })
if (res.status !== 0) process.exit(res.status || 1)
console.log('✔ 框架同步：' + pkg.name + '@' + pkg.version + ' → src/framework（' + listFiles(path.join(fw, 'src'), '').length + ' 个模块）')
