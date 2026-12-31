export const parts = { frame: '车架', fork: '前叉', post: '座杆', rim: '轮圈' }
export const modes = { factory: '原车', solid: '单色', split: '双色', fade: '渐变', zones: '分区' }
export const finishes = { factory: '原车', matte: '哑光', gloss: '亮光', metal: '金属漆', carbon: '碳纤维' }
export const swatches = [
  '#f4f5f6', '#949bac', '#212431', '#ff524f', '#ff912e', '#ffcf45',
  '#cdff43', '#19b890', '#00c8f0', '#315aff', '#8647ff', '#fa68b1',
]

export function original(profile) {
  return Object.fromEntries(Object.keys(parts).map(key => {
    const { base, accent } = profile[key]
    return [key, {
      mode: 'factory', colors: [base, accent || '#f4f5f6', '#ff524f'], finish: 'factory',
      angle: 0, pivot: 50, band: 20, marks: true, decal: null,
    }]
  }))
}

export function isStock(part) {
  return part.mode === 'factory' && part.finish === 'factory' && !part.decal
}

export function presets(profile) {
  const factory = original(profile)
  const list = [
    ['极光', 'fade', '#1fe8b1', '#2042c3', '#171a28', 'metal', 12],
    ['日落', 'fade', '#7f1d9c', '#ff522c', '#ffb02c', 'gloss', -16],
    ['竞速', 'zones', '#f6f4ed', '#ff382a', '#161c29', 'gloss', 28],
    ['青柠', 'split', '#20242d', '#c5f72e', '#212328', 'matte', -30],
    ['墨碳', 'solid', '#373e49', '#1f2329', '#23272c', 'carbon', 0],
  ]
  return [
    { name: '原车', paint: factory },
    ...list.map(([name, mode, a, b, c, finish, angle]) => {
      const paint = original(profile)
      Object.assign(paint.frame, { mode, colors: [a,b,c], finish, angle })
      const fork = mode === 'zones' ? c : mode === 'solid' ? a : b
      Object.assign(paint.fork, { mode: 'solid', colors: [fork, a, c], finish })
      for (const key of ['post', 'rim']) {
        paint[key].mode = 'solid'
        paint[key].colors[0] = '#262b34'
        paint[key].finish = finish === 'carbon' ? 'carbon' : 'matte'
      }
      return { name, paint }
    }),
  ]
}

export function preview(part, key, profile) {
  const [a,b,c] = part.colors
  const { base, accent } = profile[key]
  switch (part.mode) {
    case 'factory': return accent ? `linear-gradient(110deg,${accent} 15%,${base} 80%)` : base
    case 'split': return `linear-gradient(110deg,${a} ${part.pivot}%,${b} ${part.pivot}%)`
    case 'fade': return `linear-gradient(110deg,${a},${b})`
    case 'zones': return `linear-gradient(110deg,${a} 38%,${b} 38% 60%,${c} 60%)`
    default: return a
  }
}

export function makeDecal(profile, key, image = '') {
  const [x,y,width,angle] = profile[key].anchor
  return { x, y, width, angle, color: '#ffffff', text: image ? '' : 'RIDE', image }
}
