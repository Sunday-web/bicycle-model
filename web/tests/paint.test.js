import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createStudio } from '../src/paint/studio.js'
import { makeDecal } from '../src/paint/schemes.js'
import { readScheme, snapshot } from '../src/paint/library.js'

const giant = 'giant.propel.s.photo01'
const liv = 'giant.liv.enviliv.unicorn'
const file = data => new Blob([JSON.stringify(data)])

for (const [id, folder] of [[giant, 'propel-s'], [liv, 'enviliv-unicorn']]) {
  test(id + ' 的四组材质与展示 GLB 对应', () => {
    const base = new URL('../../models/giant/' + folder + '/', import.meta.url)
    const manifest = JSON.parse(readFileSync(new URL('model.json', base)))
    assert.equal(manifest.id, id)
    const data = readFileSync(new URL(manifest.assets.display, base))
    const gltf = JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)))
    const { profile } = createStudio(id)
    for (const [key, targets] of Object.entries({
      frame: ['frame'], fork: ['fork'], post: ['seatpost'], rim: ['wheel.front','wheel.rear'],
    })) {
      const users = gltf.meshes.filter(mesh => mesh.primitives.some(
        p => gltf.materials[p.material]?.name === profile[key].material,
      ))
      assert.deepEqual(users.map(x => x.name).sort(), targets)
    }
  })
  test(id + ' 编辑、回退、重做和恢复不修改原车与预设', () => {
    const s = createStudio(id)
    const original = JSON.stringify(s.styles)
    s.use(s.styles[1].paint, s.styles[1].name)
    s.setColor(1, '#abcdff')
    s.part = 'post'
    s.edit({ mode:'split', finish:'metal' })
    s.resetPart()
    assert.equal(s.current.mode, 'factory')
    assert.equal(s.paint.frame.colors[1], '#abcdff')
    s.step(false)
    assert.equal(s.current.finish,'metal')
    s.step(true)
    assert.equal(s.current.finish,'factory')
    s.reset()
    assert.equal(s.stock,true)
    assert.equal(JSON.stringify(s.styles),original)
  })
}
test('更换车型保留各自的编辑记录，连续调色可整步撤销', () => {
  const a = createStudio(giant), b = createStudio(liv)
  a.setColor(0,'#000000','picker')
  a.setColor(0,'#111111','picker')
  assert.equal(b.stock,true)
  a.step(false)
  assert.equal(a.stock,true)
  a.edit({ finish:'matte' })
  assert.equal(a.canRedo,false)
})
test('V2 文字涂装 JSON 往返及导入校验', async () => {
  const s = createStudio(liv)
  s.edit({ decal:makeDecal(s.profile, 'frame'), finish:'metal', mode:'zones' })
  const scheme = snapshot(liv,'白昼',s.paint)
  assert.deepEqual(await readScheme(file(scheme),liv), scheme)
  await assert.rejects(readScheme(file(scheme),giant),/其他车型/)
  for (const change of [
    {mode:'bad'}, {finish:'constructor'}, {colors:['red']}, {pivot:1000},
    {decal:{...s.current.decal,image:'https://example.invalid/image.png'}},
    {decal:{...s.current.decal,width:99999999}},
  ]) {
    const bad = structuredClone(scheme)
    Object.assign(bad.paint.frame,change)
    await assert.rejects(readScheme(file(bad),liv))
  }
})
