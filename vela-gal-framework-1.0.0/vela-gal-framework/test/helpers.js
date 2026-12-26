// 测试用假时钟：可精确推进 setTimeout，验证帧序列 / 看门狗 / 空闲隐藏
export function createClock() {
  let now = 0
  let seq = 0
  const tasks = new Map()
  return {
    now: function () { return now },
    setTimeout: function (fn, ms) {
      const id = ++seq
      tasks.set(id, { at: now + Math.max(0, Number(ms) || 0), id: id, fn: fn })
      return id
    },
    clearTimeout: function (id) { tasks.delete(id) },
    advance: function (ms) {
      const target = now + ms
      for (;;) {
        let next = null
        tasks.forEach(function (t) {
          if (t.at > target) return
          if (!next || t.at < next.at || (t.at === next.at && t.id < next.id)) next = t
        })
        if (!next) break
        tasks.delete(next.id)
        now = next.at
        next.fn()
      }
      now = target
    },
    pending: function () { return tasks.size }
  }
}
