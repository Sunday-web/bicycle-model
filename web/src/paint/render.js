import { CanvasTexture, Color, Raycaster, SRGBColorSpace, Vector2, Vector4 } from 'three'
import { isStock } from './schemes.js'

// 保留 glTF 原有法线、光照与贴图。只在 PBR 光照计算前替换指定材质的漆层。
const declarations = `
varying vec3 bikePoint;
uniform vec4 bikeBounds;
uniform vec3 bikeA, bikeB, bikeC, bikeBase;
uniform vec2 bikeAxis, bikeSurface;
uniform float bikePivot, bikeBand;
uniform int bikeMode, bikeMask;
uniform bool bikeMarks, bikeCarbon, bikeDecal;
uniform sampler2D bikeInk;
uniform vec4 bikeSticker;
uniform vec2 bikeTurn;
`
const fragment = `
vec2 bikeUV = (bikePoint.xy - bikeBounds.xy) / bikeBounds.zw;
vec3 originalPaint = diffuseColor.rgb;
float mark = 0.0;
if (bikeMask == 1) mark = smoothstep(0.58, 0.90, originalPaint.r);
if (bikeMask == 2) mark = 1.0 - smoothstep(0.42, 0.86, originalPaint.g);
if (bikeMask == 3) mark = smoothstep(0.021, 0.07, originalPaint.g)
                        + 1.0 - smoothstep(0.004, 0.017, originalPaint.g);
if (bikeMode == 0 && bikeDecal && !bikeMarks) {
  diffuseColor.rgb = mix(originalPaint, bikeBase, clamp(mark, 0.0, 1.0));
}
mark = bikeMarks ? clamp(mark, 0.0, 1.0) : 0.0;
if (bikeMode > 0) {
  vec2 axis = bikeAxis * bikeBounds.zw;
  float t = 0.5 + dot(bikeUV - 0.5, axis) / (abs(axis.x) + abs(axis.y));
  float aa = max(fwidth(t), 0.0001);
  vec3 paint = bikeA;
  if (bikeMode == 2) paint = mix(bikeA, bikeB, smoothstep(bikePivot-aa, bikePivot+aa, t));
  if (bikeMode == 3) {
    float blend = t < bikePivot ? 0.5 * t / bikePivot : 0.5 + 0.5 * (t-bikePivot) / (1.0-bikePivot);
    paint = mix(bikeA, bikeB, smoothstep(0.0, 1.0, blend));
  }
  if (bikeMode == 4) {
    float left = (1.0-bikeBand)*bikePivot;
    paint = mix(bikeA, bikeB, smoothstep(left-aa, left+aa, t));
    paint = mix(paint, bikeC, smoothstep(left+bikeBand-aa, left+bikeBand+aa, t));
  }
  diffuseColor.rgb = paint;
}
if (bikeSurface.x >= 0.0) {
  metalnessFactor = bikeSurface.x;
  roughnessFactor = bikeSurface.y;
}
if (bikeCarbon) {
  vec2 p = (bikePoint.xy + bikePoint.z * vec2(0.6,0.4)) * 250.0;
  vec2 threads = vec2(p.x+p.y,p.x-p.y);
  float visibility = 1.0 - smoothstep(0.4, 1.3, max(fwidth(threads.x), fwidth(threads.y)));
  float twill = step(2.0, mod(floor(threads.x) + floor(threads.y), 4.0));
  float strand = mix(threads.x, threads.y, twill);
  float weave = (twill-0.5)*0.64 + 0.22*sin(6.283185*strand);
  diffuseColor.rgb *= 0.45 + visibility*weave*0.56;
  roughnessFactor += weave * 0.16 * visibility;
}
diffuseColor.rgb = mix(diffuseColor.rgb, originalPaint, mark);
if (bikeDecal) {
  vec2 d = bikePoint.xy - bikeSticker.xy;
  vec2 local = vec2(dot(d,bikeTurn), dot(d,vec2(-bikeTurn.y,bikeTurn.x)));
  // 左侧同时翻转贴花的字向，避免文字成为镜像。
  if (bikePoint.z < 0.0) local.x *= -1.0;
  vec2 uvInk = local / bikeSticker.zw + 0.5;
  vec4 ink = texture2D(bikeInk, uvInk);
  float inside = step(max(abs(uvInk.x-0.5),abs(uvInk.y-0.5)),0.5);
  diffuseColor.rgb = mix(diffuseColor.rgb, ink.rgb, ink.a * inside);
}
`
const coatings = {
  matte: [0.05,0.76,0], gloss: [0.08,0.20,0.82], metal: [0.76,0.25,0.48], carbon: [0.29,0.36,0.45],
}
const modes = ['factory','solid','split','fade','zones']
const masks = [undefined,'bright','foil','rim']
function direction(vector, degrees) {
  const a = degrees * Math.PI / 180
  vector.set(Math.cos(a), Math.sin(a))
}

function textCanvas(d) {
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')
  const font = 'italic 900 120px Arial, sans-serif'
  ctx.font = font
  const w = Math.ceil(ctx.measureText(d.text).width) + 32
  canvas.width = 1024
  canvas.height = Math.ceil(1024 * 150 / Math.max(150, w))
  ctx.scale(1024 / Math.max(150,w), canvas.height / 150)
  ctx.font = font
  ctx.fillStyle = d.color
  ctx.textAlign = 'center'
  ctx.fillText(d.text, Math.max(150,w)/2, 117)
  return canvas
}

function layer(mesh, profile, redraw) {
  const stock = mesh.material
  const custom = stock.clone()
  mesh.geometry.computeBoundingBox()
  const { min, max } = mesh.geometry.boundingBox
  const bounds = new Vector4(min.x,min.y,max.x-min.x,max.y-min.y)
  const u = {
    bikeBounds: bounds, bikeBase: new Color(profile.base), bikeA: new Color(), bikeB: new Color(), bikeC: new Color(),
    bikeAxis: new Vector2(), bikeSurface: new Vector2(), bikePivot: 0.5, bikeBand: 0.2,
    bikeMode: 0, bikeMask: masks.indexOf(profile.mask), bikeMarks: true,
    bikeCarbon: false, bikeDecal: false, bikeInk: null, bikeSticker: new Vector4(), bikeTurn: new Vector2(),
  }
  const uniforms = Object.fromEntries(Object.entries(u).map(([key,value]) => [key, { value }]))
  custom.customProgramCacheKey = () => 'bike-paint-v2'
  custom.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, uniforms)
    shader.vertexShader = 'varying vec3 bikePoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nbikePoint = position;')
    shader.fragmentShader = declarations + shader.fragmentShader.replace(
      '#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + fragment)
  }

  let lastInk, decal
  function position() {
    const image = uniforms.bikeInk.value?.image
    if (!image || !decal) return
    const w = decal.width / 1000
    u.bikeSticker.set(min.x + bounds.z*decal.x/100, min.y + bounds.w*decal.y/100, w, w*image.height/image.width)
    direction(u.bikeTurn, decal.angle)
  }
  function sticker(next) {
    decal = next
    const id = next && (next.image || next.color + next.text)
    if (id === lastInk) return position()
    lastInk = id
    uniforms.bikeInk.value?.dispose()
    uniforms.bikeInk.value = null
    uniforms.bikeDecal.value = false
    if (!next) return
    const upload = source => {
      if (lastInk !== id || !decal) return
      const texture = new CanvasTexture(source)
      texture.colorSpace = SRGBColorSpace
      texture.anisotropy = 4
      uniforms.bikeInk.value = texture
      uniforms.bikeDecal.value = true
      position()
      redraw()
    }
    if (next.image) {
      const image = new Image()
      image.onload = () => upload(image)
      image.src = next.image
    } else upload(textCanvas(next))
  }

  function update(part) {
    sticker(part.decal)
    if (isStock(part)) {
      mesh.material = stock
      return
    }
    mesh.material = custom
    const coat = coatings[part.finish]
    if (custom.isMeshPhysicalMaterial) custom.clearcoat = coat ? coat[2] : stock.clearcoat
    u.bikeSurface.set(coat?.[0] ?? -1, coat?.[1] ?? -1)
    uniforms.bikeMode.value = modes.indexOf(part.mode)
    uniforms.bikeMarks.value = part.marks
    uniforms.bikeCarbon.value = part.finish === 'carbon'
    uniforms.bikePivot.value = part.pivot / 100
    uniforms.bikeBand.value = part.band / 100
    direction(u.bikeAxis, part.angle)
    u.bikeA.set(part.colors[0])
    u.bikeB.set(part.colors[1])
    u.bikeC.set(part.colors[2])
  }
  return {
    update,
    dispose() {
      sticker(null)
      mesh.material = stock
      custom.dispose()
    },
  }
}

export function createPaint(model, profile, redraw) {
  const layers = []
  model.traverse(mesh => {
    if (!mesh.isMesh) return
    for (const [key, part] of Object.entries(profile)) {
      if (mesh.material.name === part.material) layers.push({ key, mesh, ...layer(mesh, part, redraw) })
    }
  })
  return {
    // 只拾取指定部件的漆面，投影坐标与着色器保持一致。
    pick(key, camera, point) {
      const ray = new Raycaster()
      ray.setFromCamera(point, camera)
      const targets = layers.filter(item => item.key === key).map(item => item.mesh)
      const [hit] = ray.intersectObjects(targets, false)
      if (!hit) return null
      const local = hit.object.worldToLocal(hit.point)
      const { min, max } = hit.object.geometry.boundingBox
      const percent = axis => Math.min(100, Math.max(0,
        Math.round(1000 * (local[axis] - min[axis]) / (max[axis] - min[axis])) / 10))
      return { x: percent('x'), y: percent('y') }
    },
    apply(paint) {
      for (const item of layers) item.update(paint[item.key])
      redraw()
    },
    dispose() { layers.forEach(item => item.dispose()) },
  }
}
