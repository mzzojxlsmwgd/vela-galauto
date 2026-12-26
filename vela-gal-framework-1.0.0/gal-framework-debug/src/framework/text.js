// vela-gal-framework · 文本工具
// 换行 / 分页 / 自动播放停留。正文页与关于页共用；不依赖任何平台模块。

import { DEFAULT_CONFIG } from './config.js'

const BREAK_AFTER = '，。！？；：、）」』】》…—'

/**
 * 按每行 cpl 个字符硬折行，优先在标点之后断开（避免标点跑到行首）。
 * 保留原文里的 \n（视为强制换行）。
 */
export function wrapText(text, cpl) {
  const width = Math.max(1, Math.floor(Number(cpl) || 1))
  const lines = []
  const raws = String(text === undefined || text === null ? '' : text).split('\n')
  for (let i = 0; i < raws.length; i++) {
    let s = raws[i]
    if (s === '') { lines.push(''); continue }
    while (s.length > width) {
      let cut = width
      const lo = Math.max(2, width - 8)
      for (let k = width; k > lo; k--) {
        if (BREAK_AFTER.indexOf(s.charAt(k - 1)) >= 0) { cut = k; break }
      }
      lines.push(s.slice(0, cut))
      s = s.slice(cut)
    }
    lines.push(s)
  }
  return lines.length ? lines : ['']
}

/** 把文本按「每行 cpl 字、每页 lpp 行」切页 */
export function paginateText(text, cpl, lpp) {
  const per = Math.max(1, Math.floor(Number(lpp) || 1))
  const lines = wrapText(text, cpl)
  const pages = []
  for (let i = 0; i < lines.length; i += per) pages.push(lines.slice(i, i + per))
  return pages.length ? pages : [['']]
}

/**
 * 自动播放停留：基础 autoBase + 每字 autoMs，夹在 autoMin~autoMax 毫秒。
 */
export function autoDelay(text, autoMs, config) {
  const r = (config || DEFAULT_CONFIG).reader
  const n = String(text === undefined || text === null ? '' : text).replace(/\s/g, '').length
  const per = Number(autoMs) || 0
  return Math.max(r.autoMin, Math.min(r.autoMax, Math.round(r.autoBase + n * per)))
}
