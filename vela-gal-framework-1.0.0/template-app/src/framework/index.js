// vela-gal-framework · 统一入口
// 核心层不依赖任何 @system.* 模块，可同时在 Vela 快应用与 Node 中加载。

export {
  FRAMEWORK_VERSION,
  AXES,
  DEFAULT_CONFIG,
  defineConfig,
  cloneConfig,
  defaultSettings
} from './config.js'

export { wrapText, paginateText, autoDelay } from './text.js'
export { normalizeSettings, fastLevel, nextFastPatch } from './settings.js'
export { createStorage, createMemoryStorage, fullKey } from './storage.js'
export { createFxController } from './fx.js'
export { createRollbackHistory } from './rollback.js'
export { createVoiceController, resolveVoiceSrc } from './voice.js'
export { createCgViewport } from './cg.js'
export { createIdleWatcher, readX, readY, readDir } from './ui.js'
