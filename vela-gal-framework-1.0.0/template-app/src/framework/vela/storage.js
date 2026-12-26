// Vela 适配层：@system.storage → 框架的 { get, set } 适配器
// 仅在 Vela 构建中可用；核心层不引用本文件。

import storage from '@system.storage'

export function createVelaStorage() {
  return {
    get: function (key, done) {
      storage.get({
        key: key,
        default: '',
        success: function (v) { if (done) done(v || '') },
        fail: function () { if (done) done('') }
      })
    },
    set: function (key, value, done) {
      storage.set({
        key: key,
        value: value,
        success: function () { if (done) done(true) },
        fail: function () { if (done) done(false) }
      })
    }
  }
}
