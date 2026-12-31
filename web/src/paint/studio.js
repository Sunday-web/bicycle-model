import { reactive, markRaw } from 'vue'
import profiles from './profiles.json' with { type: 'json' }
import { presets, isStock } from './schemes.js'

// 草稿按车型留在当前页面。采用不可变的部件快照，撤销时不重复拷贝图片。
export function createStudio(id) {
  const profile = profiles[id]
  if (!profile) return null
  const styles = presets(profile)
  const factory = styles[0].paint
  const history = []
  const future = []
  let previous = '', time = 0
  const studio = reactive({
    id, profile: markRaw(profile), styles: markRaw(styles), part: 'frame', tool: 'color',
    draft: markRaw({ paint: factory, title: '原车', source: null }),
    canUndo: false, canRedo: false,
    get paint() { return this.draft.paint },
    get current() { return this.paint[this.part] },
    get stock() { return Object.values(this.paint).every(isStock) },
    get title() { return this.stock ? '原车' : this.draft.title },
    get preset() { return this.stock ? '原车' : styles.find(x => this.paint === x.paint)?.name },
    use(paint, title, source = null, group = '') {
      const now = Date.now()
      if (!group || group !== previous || now - time > 500) history.push(this.draft)
      if (history.length > 32) history.shift()
      future.length = 0
      this.canUndo = true
      this.canRedo = false
      previous = group
      time = now
      this.draft = markRaw({ paint, title, source })
    },
    edit(changes, group) {
      const part = { ...this.current, ...changes }
      this.use({ ...this.paint, [this.part]: part }, '自定义', this.draft.source,
        group ? this.part + group : '')
    },
    setColor(i, value, group) {
      const colors = [...this.current.colors]
      colors[i] = value
      this.edit({ colors, mode: this.current.mode === 'factory' ? 'solid' : this.current.mode }, group)
    },
    reset() { this.use(factory, '原车') },
    resetPart() { this.edit(factory[this.part]) },
    step(redo) {
      const from = redo ? future : history
      if (!from.length) return
      previous = ''
      const to = redo ? history : future
      to.push(this.draft)
      this.draft = from.pop()
      this.canRedo = !!future.length
      this.canUndo = !!history.length
    },
  })
  return studio
}
