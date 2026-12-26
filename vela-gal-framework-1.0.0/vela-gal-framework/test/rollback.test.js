import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig } from '../src/config.js'
import { createRollbackHistory } from '../src/rollback.js'

function snap(key, extra) {
  return Object.assign({ key: key, line: key }, extra || {})
}

test('记录 / 重复键合并 / 栈顶即当前', () => {
  const h = createRollbackHistory({ config: defineConfig() })
  assert.equal(h.record({ key: 'L1', kind: 'say', snapshot: snap('L1'), label: 'L1' }), true)
  assert.equal(h.record({ key: 'L1', kind: 'say', snapshot: snap('L1', { x: 1 }), label: 'L1' }), false)
  assert.equal(h.size(), 1)
  assert.equal(h.top().snapshot.x, 1)
  assert.equal(h.record({ key: 'L2', kind: 'say', snapshot: snap('L2'), label: 'L2' }), true)
  assert.deepEqual(h.labels(), ['L1', 'L2'])
  assert.equal(h.rewind().key, 'L1')
  assert.equal(h.size(), 1)
  assert.equal(h.rewind(), null)
  assert.equal(h.blockedReason(), 'empty')
})

test('容量限制：超出后丢最旧的帧', () => {
  const h = createRollbackHistory({ config: defineConfig(), limit: 3 })
  for (const k of ['L1', 'L2', 'L3', 'L4', 'L5']) h.record({ key: k, kind: 'say', snapshot: snap(k) })
  assert.deepEqual(h.labels(), ['L3', 'L4', 'L5'])
  assert.equal(h.rewind().key, 'L4')
  assert.equal(h.rewind().key, 'L3')
  assert.equal(h.rewind(), null)
  h.setLimit(2)
  assert.equal(h.size(), 1)
})

test('选项回退关闭：选项是边界，做出选择后不能退回选项界面', () => {
  const h = createRollbackHistory({ config: defineConfig({ rollback: { allowChoice: false } }) })
  h.record({ key: 'L1', kind: 'say', snapshot: snap('L1') })
  h.record({ key: 'L2', kind: 'say', snapshot: snap('L2') })
  h.record({ key: 'C', kind: 'choice', snapshot: { key: 'C', choices: ['A', 'B'] } })
  h.record({ key: 'A1', kind: 'say', snapshot: snap('A1') })
  h.record({ key: 'A2', kind: 'say', snapshot: snap('A2') })

  assert.equal(h.rewind().key, 'A1')            // A2 → A1 可以
  assert.equal(h.blockedReason(), 'choice')
  assert.equal(h.canRewind(), false)
  assert.equal(h.rewind(), null)                // A1 → C 被挡住
  assert.equal(h.size(), 4)
  assert.equal(h.top().key, 'A1')
})

test('选项回退开启：可回到选项界面并重选另一条分支', () => {
  const h = createRollbackHistory({ config: defineConfig({ rollback: { allowChoice: true } }) })
  h.record({ key: 'L1', kind: 'say', snapshot: snap('L1') })
  h.record({ key: 'L2', kind: 'say', snapshot: snap('L2') })
  h.record({ key: 'C', kind: 'choice', snapshot: { key: 'C', choices: ['A', 'B'] } })
  h.record({ key: 'A1', kind: 'say', snapshot: snap('A1') })
  const c = h.rewind()
  assert.equal(c.key, 'C')
  assert.deepEqual(c.snapshot.choices, ['A', 'B'])   // 选项列表随快照恢复
  assert.equal(h.top().kind, 'choice')
  // 重选 B
  h.record({ key: 'B1', kind: 'say', snapshot: snap('B1') })
  assert.deepEqual(h.labels(), ['L1', 'L2', 'C', 'B1'])
  assert.equal(h.rewind().key, 'C')
  // 还在选项界面（尚未选择）时，可以退回到上一句
  assert.equal(h.rewind().key, 'L2')
  assert.deepEqual(h.labels(), ['L1', 'L2'])
})

test('单次覆盖 allowChoice 选项', () => {
  const h = createRollbackHistory({ config: defineConfig({ rollback: { allowChoice: false } }) })
  h.record({ key: 'C', kind: 'choice', snapshot: snap('C') })
  h.record({ key: 'A1', kind: 'say', snapshot: snap('A1') })
  assert.equal(h.peekRewind(), null)
  assert.equal(h.peekRewind({ allowChoice: true }).key, 'C')
  assert.equal(h.blockedReason(), 'choice')
  assert.equal(h.blockedReason({ allowChoice: true }), '')
})

test('rewindMany 连续回退', () => {
  const h = createRollbackHistory({ config: defineConfig({ rollback: { allowChoice: true } }) })
  for (const k of ['L1', 'L2', 'C', 'A1', 'A2', 'A3']) {
    h.record({ key: k, kind: k === 'C' ? 'choice' : 'say', snapshot: snap(k) })
  }
  const r = h.rewindMany(10)
  assert.equal(r.moved, 5)
  assert.equal(r.entry.key, 'L1')
  assert.equal(h.size(), 1)
})
