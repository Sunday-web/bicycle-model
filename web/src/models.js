// 从车型清单读取名称与版本。Vite 只导入资源 URL，GLB 在选中后才请求。
const manifests = import.meta.glob('../../models/*/*/model.json', { eager: true, import: 'default' })
const media = import.meta.glob([
  '../../models/*/*/{display,print}/**/*.glb',
  '../../models/*/*/display/*/preview/01-drive.png',
  '../../previews/01-drive.png',
], { eager: true, query: '?url', import: 'default' })

const defaultId = 'giant.propel.s.photo01'
const descriptions = {
  'giant.propel.s.photo01': { display: '原车紫银涂装', print: '190 mm 摆件 · 含底座' },
  'giant.liv.enviliv.unicorn': { display: '珍珠白 · 拉丝银' },
}
const labels = { display: '展示版', print: '打印版' }

// 清单路径以项目根目录为基准做归一化，最终 URL 仍由 Vite 处理部署前缀。
function resolveMedia(manifestPath, relativePath) {
  const base = new URL(manifestPath, 'file:///web/src/')
  const path = decodeURIComponent(new URL(relativePath, base).pathname)
  return media['../..' + path]
}

function readModel([path, manifest]) {
  const { id, brand, family, size, nickname, assets } = manifest
  const name = [family, size].filter(Boolean).join(' ')
  const versions = []
  for (const [key, label] of Object.entries(labels)) {
    const file = assets?.[key]
    if (!file) continue
    const url = resolveMedia(path, file)
    if (!url) throw new Error(`找不到 ${id} 的${label}文件 ${file}`)
    versions.push({ id: key, label, description: descriptions[id]?.[key], file: file.split('/').at(-1), url })
  }
  return {
    id, brand, name, size, nickname, versions,
    label: [name, nickname].filter(Boolean).join(' · '),
    poster: manifest.thumbnail && resolveMedia(path, manifest.thumbnail),
  }
}

export const models = Object.entries(manifests)
  .filter(([, manifest]) => manifest.assets?.display)
  .map(readModel)
export const defaultModel = models.find(model => model.id === defaultId) ?? models[0]
export const brands = [...new Set([defaultModel.brand, ...models.map(model => model.brand)])]
  .map(name => ({ name, models: models.filter(model => model.brand === name) }))
