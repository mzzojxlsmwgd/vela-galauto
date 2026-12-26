// Vela 适配层：@system.audio（全局单例）→ 框架的 { play, stop, release } 适配器
// 单例回调统一在这里挂 / 摘；页面销毁时调 voice.destroy() → release() 摘掉回调，
// 避免正文页播语音时回调到已销毁的页面。

import audio from '@system.audio'

export function createVelaAudio() {
  return {
    play: function (src, handlers) {
      try {
        const h = handlers || {}
        audio.onended = function () { if (h.onEnded) h.onEnded() }
        audio.onerror = function (e) { if (h.onError) h.onError(e) }
        audio.src = src
        audio.play()
        return true
      } catch (e) {
        return false
      }
    },
    stop: function () {
      try { audio.stop() } catch (e) {}
    },
    release: function () {
      try {
        audio.onended = null
        audio.onerror = null
      } catch (e) {}
    }
  }
}
