// Vela 适配层：@system.brightness → 屏幕常亮开关
// 需要在 manifest.json 的 features 里声明 system.brightness。

import brightness from '@system.brightness'

export function createKeepScreenOn() {
  return function (on) {
    try {
      brightness.setKeepScreenOn({ keepScreenOn: !!on })
    } catch (e) {
      // 某些固件没有这个接口：只放弃常亮，不影响阅读
    }
  }
}
