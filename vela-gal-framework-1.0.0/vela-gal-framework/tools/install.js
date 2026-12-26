#!/usr/bin/env node
// 把框架源码安装到某个 Vela 快应用工程：<app>/src/framework/
// 用法：node tools/install.js ../gal-framework-debug [--quiet]
// 安装后可这样引用：import { createFxController } from '../../framework/index.js'
// 适配层：import { createVelaAudio } from '../../framework/vela/audio.js'

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '..')
const srcRoot = path.join(root, 'src')
const quiet = process.argv.indexOf('--quiet') >= 0
const args = process.argv.slice(2).filter((a) => a.charAt(0) !== '-')
const targetArg = args[0]

if (!targetArg) {
  console.error('用法: node tools/install.js <快应用工程目录> [--quiet]')
  process.exit(1)
}

const appDir = path.resolve(process.cwd(), targetArg)
const destRoot = path.join(appDir, 'src', 'framework')
if (!fs.existsSync(path.join(appDir, 'src'))) {
  console.error('✖ 目标目录没有 src/：' + appDir)
  process.exit(1)
}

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

const files = listFiles(srcRoot, '')
if (fs.existsSync(destRoot)) fs.rmSync(destRoot, { recursive: true, force: true })
for (const rel of files) {
  const from = path.join(srcRoot, rel)
  const to = path.join(destRoot, rel)
  fs.mkdirSync(path.dirname(to), { recursive: true })
  fs.copyFileSync(from, to)
}

// 写一份清单，调试工程的构建脚本可以据此核对「装进去的就是当前框架」
const pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'))
fs.writeFileSync(path.join(destRoot, 'manifest.json'), JSON.stringify({
  name: pkg.name,
  version: pkg.version,
  files: files
}, null, 2) + '\n')

if (!quiet) {
  console.log('✔ ' + pkg.name + '@' + pkg.version + ' → ' + path.relative(process.cwd(), destRoot) +
    '（' + files.length + ' 个模块）')
}
