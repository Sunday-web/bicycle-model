import { parts, modes, finishes } from './schemes.js'

const format = 'road-paint/2'
const maxImage = 2 * 1024 * 1024
const assert = (ok, message = '涂装文件格式或参数有误') => {
  if (!ok) throw new Error(message)
}
const color = value => typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)
const range = (n, min, max) => Number.isFinite(n) && n >= min && n <= max

export function snapshot(model, name, paint) {
  return { format, model, name, paint: JSON.parse(JSON.stringify(paint)) }
}

export async function readScheme(file, model) {
  assert(file.size <= 9 * 1024 * 1024, '方案文件不能超过 9 MB')
  let data
  try { data = JSON.parse(await file.text()) } catch { throw new Error('请选择有效的 JSON 方案文件') }
  assert(data?.format === format, '不支持此方案格式，请选择 V2 涂装文件')
  assert(data.model === model, '此方案属于其他车型，请切换车型后导入')
  assert(typeof data.name === 'string' && data.name.trim() && data.name.length <= 40)
  const paint = {}
  for (const key of Object.keys(parts)) {
    const p = data.paint?.[key]
    assert(p && typeof p.mode === 'string' && Object.hasOwn(modes, p.mode))
    assert(typeof p.finish === 'string' && Object.hasOwn(finishes, p.finish))
    assert(Array.isArray(p.colors) && p.colors.length === 3 && p.colors.every(color))
    assert(typeof p.marks === 'boolean' && range(p.angle,-180,180) && range(p.pivot,5,95) && range(p.band,5,80))
    const { mode, colors, finish, angle, pivot, band, marks } = p
    const clean = { mode, colors, finish, angle, pivot, band, marks, decal: null }
    if (p.decal !== null) {
      assert(p.decal && typeof p.decal === 'object')
      const d = p.decal
      assert(color(d.color) && typeof d.text === 'string' && d.text.length <= 32)
      assert(range(d.x,0,100) && range(d.y,0,100) && range(d.width,10,400) && range(d.angle,-180,180))
      assert(typeof d.image === 'string' && d.image.length <= maxImage)
      if (d.image) {
        assert(/^data:image\/(png|webp|jpeg);base64,[a-z0-9+/]+=*$/i.test(d.image), '贴图格式无效')
        const img = new Image()
        img.src = d.image
        await img.decode().catch(() => { throw new Error('贴图无法读取') })
        assert(Math.max(img.width,img.height) <= 1024, '贴图分辨率过大')
      }
      const { x,y,width,angle,color: ink,text,image } = d
      clean.decal = { x,y,width,angle,color: ink,text,image }
    }
    paint[key] = clean
  }
  return snapshot(model, data.name.trim(), paint)
}

export async function readSticker(file) {
  assert(['image/jpeg','image/png','image/webp'].includes(file.type), '请选择 PNG、JPG 或 WebP')
  assert(file.size <= 5 * 1024 * 1024, '请使用不超过 5 MB 的图片')
  const image = await createImageBitmap(file).catch(() => { throw new Error('图片无法读取') })
  const canvas = document.createElement('canvas')
  const scale = Math.min(1, 1024 / Math.max(image.width, image.height))
  canvas.width = Math.max(1, Math.round(image.width * scale))
  canvas.height = Math.max(1, Math.round(image.height * scale))
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height)
  image.close()
  const url = canvas.toDataURL('image/webp', 0.92)
  assert(url.length <= maxImage, '贴图过大，请减小图片分辨率')
  return url
}

export function downloadScheme(scheme) {
  const data = snapshot(scheme.model, scheme.name, scheme.paint)
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = scheme.name.replace(/[^\p{L}\p{N} ._-]/gu, '_') + '.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
}

// 每个方案独立写入，贴图随方案保存在当前站点的 IndexedDB。
function transact(mode, action) {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('road-bike-paint', 1)
    request.onupgradeneeded = () => {
      const store = request.result.createObjectStore('schemes', { keyPath: 'id', autoIncrement: true })
      store.createIndex('model', 'model')
    }
    request.onerror = () => reject(request.error)
    request.onsuccess = () => {
      const db = request.result
      try {
        const tx = db.transaction('schemes', mode)
        const op = action(tx.objectStore('schemes'))
        tx.oncomplete = () => resolve(op.result)
        tx.onabort = () => reject(tx.error)
      } catch (error) { reject(error) }
      finally { db.close() }
    }
  })
}
export const list = model => transact('readonly', store => store.index('model').getAll(model))
export const save = scheme => transact('readwrite', store => store.put({ ...scheme, updated: Date.now() }))
export const remove = id => transact('readwrite', store => store.delete(id))
