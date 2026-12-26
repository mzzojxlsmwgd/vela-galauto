// vela-gal-framework · 回退（历史栈）
// 只维护「快照栈 + 回退规则」，不关心快照里装的是什么（背景 / 立绘 / CG / 台词 /
// 选项 / 语音标记都由应用自己打包）。所有函数不依赖平台模块。
//
// 条目结构（entry）：
//   { key: 唯一键（同一句重复 record 会被合并）,
//     kind: 'say' | 'choice' | 'end' | 自定义,
//     snapshot: 应用自己的状态快照（框架不读不改）,
//     label: 调试/轨迹显示用短标签（可选） }
//
// 选项语义（rollback.allowChoice）：
//   true  —— 允许跨过已做的选择：从分支第一句回退会回到「选项界面」那一帧，
//            应用按快照恢复选项列表，玩家可以重选。
//   false —— 选项是回退边界：做出选择后回退会在分支第一句停住（blocked: 'choice'）；
//            但还停在选项界面、尚未选择时，仍然可以退回到上一句。
//
// 栈顶永远是「当前状态」；rewind() 弹出栈顶，让上一帧成为当前帧并返回它。

import { DEFAULT_CONFIG } from './config.js'

function clampInt(v, lo, hi, dflt) {
  const n = Math.round(Number(v))
  if (!isFinite(n)) return dflt
  return Math.max(lo, Math.min(hi, n))
}

/**
 * @param {object} [options]
 * @param {object} [options.config]        defineConfig() 结果
 * @param {number} [options.limit]         历史容量（≥2）
 * @param {boolean} [options.allowChoice]  是否允许跨选项回退
 */
export function createRollbackHistory(options) {
  const opts = options || {}
  const cfg = (opts.config || DEFAULT_CONFIG).rollback
  let limit = clampInt(opts.limit !== undefined ? opts.limit : cfg.limit, 2, 500, cfg.limit)
  let allowChoice = opts.allowChoice !== undefined ? !!opts.allowChoice : !!cfg.allowChoice
  let entries = []

  function normalizeEntry(entry) {
    if (!entry || typeof entry !== 'object') return null
    return {
      key: entry.key,
      kind: entry.kind || 'say',
      snapshot: entry.snapshot,
      label: entry.label === undefined ? '' : String(entry.label)
    }
  }

  function trim() {
    while (entries.length > limit) entries.shift()
  }

  /**
   * 记录一帧。若 key 与栈顶相同，只更新栈顶快照（不算新的一步）。
   * @returns {boolean} 是否新增了条目
   */
  function record(entry) {
    const e = normalizeEntry(entry)
    if (!e) return false
    const n = entries.length
    if (n && entries[n - 1].key === e.key) {
      entries[n - 1] = e
      return false
    }
    entries.push(e)
    trim()
    return true
  }

  function choiceAllowed(o) {
    if (o && o.allowChoice !== undefined) return !!o.allowChoice
    return allowChoice
  }

  /**
   * 查看「退一步会到哪」而不真的弹栈。
   * @returns {object|null} 目标条目；空栈 / 被选项边界挡住时返回 null
   */
  function peekRewind(o) {
    const n = entries.length
    if (n < 2) return null
    const cur = entries[n - 1]
    const prev = entries[n - 2]
    if (!choiceAllowed(o) && cur.kind !== 'choice' && prev.kind === 'choice') return null
    return prev
  }

  /**
   * 退一步。成功后栈顶变为目标条目，并返回它（含 snapshot）。
   * @returns {object|null}
   */
  function rewind(o) {
    const target = peekRewind(o)
    if (!target) return null
    entries.pop()
    return entries[entries.length - 1]
  }

  /** 不能回退的原因：''（可以）/ 'empty'（已在最早）/ 'choice'（被选项边界挡住） */
  function blockedReason(o) {
    const n = entries.length
    if (n < 2) return 'empty'
    if (peekRewind(o)) return ''
    const cur = entries[n - 1]
    const prev = entries[n - 2]
    if (!choiceAllowed(o) && cur.kind !== 'choice' && prev.kind === 'choice') return 'choice'
    return 'empty'
  }

  function canRewind(o) { return !!peekRewind(o) }

  /** 连续回退 count 步，返回实际退回的步数与最终条目 */
  function rewindMany(count, o) {
    let n = Math.max(0, Math.floor(Number(count) || 0))
    let moved = 0
    let last = null
    while (moved < n) {
      const r = rewind(o)
      if (!r) break
      last = r
      moved++
    }
    return { moved: moved, entry: last }
  }

  function setLimit(n) {
    limit = clampInt(n, 2, 500, limit)
    trim()
    return limit
  }

  function setAllowChoice(on) { allowChoice = !!on }

  function size() { return entries.length }
  function getLimit() { return limit }
  function getAllowChoice() { return allowChoice }
  function top() { return entries.length ? entries[entries.length - 1] : null }
  function list() { return entries.slice() }
  function labels() {
    const out = []
    for (let i = 0; i < entries.length; i++) out.push(entries[i].label || String(entries[i].key))
    return out
  }
  function clear() { entries = [] }

  return {
    record: record,
    peekRewind: peekRewind,
    rewind: rewind,
    rewindMany: rewindMany,
    canRewind: canRewind,
    blockedReason: blockedReason,
    setLimit: setLimit,
    getLimit: getLimit,
    setAllowChoice: setAllowChoice,
    getAllowChoice: getAllowChoice,
    size: size,
    top: top,
    list: list,
    labels: labels,
    clear: clear
  }
}
