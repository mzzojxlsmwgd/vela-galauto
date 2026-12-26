// 调试快应用的演示数据：全部为原创测试内容，不含任何 gal 素材。

// ---------------------------------------------------------------- 闪白预设
// 帧序列固定用框架默认的 7 帧（相对强度 [0,.5,1,1,.5,.1333,0]），这里只改峰值与帧长
export const FLASH_PRESETS = [
  { id: 'std', name: '标准', peak: 0.9, frameMs: 45 },
  { id: 'quick', name: '短促', peak: 0.9, frameMs: 28 },
  { id: 'soft', name: '柔和', peak: 0.55, frameMs: 45 }
]

// ---------------------------------------------------------------- 抖动选项
export const SHAKE_AXES = [
  { id: 'y', name: '纵向' },
  { id: 'x', name: '横向' },
  { id: 'xy', name: '双向' }
]
export const SHAKE_AMPS = [2, 4, 6]
export const SHAKE_RATES = [
  { ms: 24, name: '快' },
  { ms: 32, name: '标准' },
  { ms: 48, name: '慢' }
]
export const SHAKE_FRAMES = 8

// ---------------------------------------------------------------- 回退选项演示剧本
// kind: 'say' 对白 / 'choice' 选项 / 'end' 演示结束
// bg 切换用来肉眼确认「回退会把背景一起还原」；branch 用于标签配色
const BG_NIGHT = '/common/img/bg/rb_night.png'
const BG_COCOA = '/common/img/bg/rb_cocoa.png'
const BG_COFFEE = '/common/img/bg/rb_coffee.png'

export const RB_START = 'L1'

export const RB_NODES = {
  L1: {
    kind: 'say', label: 'L1', sp: '旁白', tag: '开场', branch: '',
    text: '夜色很浅，调试台只亮着一盏灯。',
    bg: BG_NIGHT, next: 'L2'
  },
  L2: {
    kind: 'say', label: 'L2', sp: '林澈', tag: '开场', branch: '',
    text: '先把回退功能试一遍吧。',
    bg: BG_NIGHT, next: 'C1'
  },
  C1: {
    kind: 'choice', label: 'C1', tag: '选项界面', branch: '',
    prompt: '选一杯饮料，看看回退能不能回到这里：',
    bg: BG_NIGHT,
    options: [
      { x: '热可可（分支 A）', g: 'A1' },
      { x: '冰美式（分支 B）', g: 'B1' }
    ]
  },
  A1: {
    kind: 'say', label: 'A1', sp: '林澈', tag: '分支 A · 热可可', branch: 'A',
    text: '热可可很甜，像把冬天捧在手心。',
    bg: BG_COCOA, next: 'A2'
  },
  A2: {
    kind: 'say', label: 'A2', sp: '林澈', tag: '分支 A · 热可可', branch: 'A',
    text: '再往后走一句，然后试着回退。',
    bg: BG_COCOA, next: 'A3'
  },
  A3: {
    kind: 'say', label: 'A3', sp: '旁白', tag: '分支 A · 热可可', branch: 'A',
    text: 'A 线结束。点「回退」，看能不能一路退回选项前。',
    bg: BG_COCOA, next: 'END'
  },
  B1: {
    kind: 'say', label: 'B1', sp: '林澈', tag: '分支 B · 冰美式', branch: 'B',
    text: '冰美式很苦，正好提神。',
    bg: BG_COFFEE, next: 'B2'
  },
  B2: {
    kind: 'say', label: 'B2', sp: '林澈', tag: '分支 B · 冰美式', branch: 'B',
    text: 'B 线第二句：换一条分支，回退栈也重新记。',
    bg: BG_COFFEE, next: 'B3'
  },
  B3: {
    kind: 'say', label: 'B3', sp: '旁白', tag: '分支 B · 冰美式', branch: 'B',
    text: 'B 线结束。点「重开」可以再选一次。',
    bg: BG_COFFEE, next: 'END'
  },
  END: {
    kind: 'end', label: 'END', sp: '', tag: '演示结束', branch: '',
    text: '演示结束。点「重开」回到开场，或者回退看看历史。',
    bg: BG_NIGHT, next: ''
  }
}

// ---------------------------------------------------------------- CG 鉴赏测试图
// 3 组 × 3 张，全部为 960×540 的 16:9 程序化生成图
export const CG_GROUPS = [
  {
    n: '星港夜色', th: '/common/img/t/g0.png',
    im: ['/common/img/cg/cg0.png', '/common/img/cg/cg1.png', '/common/img/cg/cg2.png']
  },
  {
    n: '午后窗边', th: '/common/img/t/g1.png',
    im: ['/common/img/cg/cg3.png', '/common/img/cg/cg4.png', '/common/img/cg/cg5.png']
  },
  {
    n: '雨夜霓虹', th: '/common/img/t/g2.png',
    im: ['/common/img/cg/cg6.png', '/common/img/cg/cg7.png', '/common/img/cg/cg8.png']
  }
]

// ---------------------------------------------------------------- 首页入口
export const HOME_ENTRIES = [
  { key: 'flash', uri: 'pages/flash', badge: '闪', title: '闪白效果', desc: '开关 / 预设 / 跳过', color: '#c9507f' },
  { key: 'shake', uri: 'pages/shake', badge: '抖', title: '抖动选项', desc: '方向 / 幅度 / 节奏', color: '#c98a3a' },
  { key: 'rollback', uri: 'pages/rollback', badge: '退', title: '回退选项', desc: '选项边界 / 容量', color: '#2a9d94' },
  { key: 'voice', uri: 'pages/voice', badge: '声', title: '语音功能', desc: 'TTS / 等待 / 静音', color: '#7b5fd6' },
  { key: 'cg', uri: 'pages/cg', badge: '图', title: 'CG 鉴赏', desc: '16:9 / 放大 / 拖动', color: '#3f78d8' },
  { key: 'credits', uri: 'pages/credits', badge: '谢', title: '鸣谢', desc: '来源 / 工具 / 声明', color: '#55657f' }
]
