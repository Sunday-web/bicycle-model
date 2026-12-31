import {
  ACESFilmicToneMapping, Box3, CanvasTexture, DirectionalLight, Group, HemisphereLight,
  Mesh, MeshBasicMaterial, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene,
  Vector3, WebGLRenderer,
} from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { createPaint } from './paint/render.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'

export const defaultView = 'quarter'
const views = {
  quarter: [-1, 0.24, 0.38],
  drive: [-1, 0.04, 0],
  left: [1, 0.06, 0],
  top: [-0.025, 1, 0],
}

function releaseModel(model) {
  const resources = new Set()
  const bitmaps = new Set()
  model?.traverse((object) => {
    if (!object.isMesh) return
    resources.add(object.geometry)
    for (const material of [object.material].flat()) {
      resources.add(material)
      for (const value of Object.values(material)) {
        if (!value?.isTexture) continue
        resources.add(value)
        if (typeof value.image?.close === 'function') bitmaps.add(value.image)
      }
    }
  })
  resources.forEach((resource) => resource.dispose())
  bitmaps.forEach((bitmap) => bitmap.close())
}

async function readModel(url, signal, onProgress) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  const size = Number(response.headers.get('content-length'))
  if (!size || !response.body) return response.arrayBuffer()
  const reader = response.body.getReader()
  const chunks = []
  let received = 0
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    chunks.push(value)
    received += value.byteLength
    onProgress(Math.min(99, Math.round(received / size * 100)))
  }
  return new Blob(chunks).arrayBuffer()
}

function prepareModel(gltf) {
  const model = new Group()
  const content = new Group()
  model.add(content)
  content.add(gltf.scene)

  // 两份资产的局部轴向不同，以后轴至前轴的方向统一到 +Z。
  content.updateMatrixWorld(true)
  const mounts = new Map()
  gltf.scene.traverse((node) => {
    // GLTFLoader 会清理节点名，userData.name 保留 GLB 原名。
    const name = node.userData.name?.replace(/\.\d{3}$/, '')
    if (name === 'mount.origin' || name === 'mount.frontAxle') mounts.set(name, node)
  })
  const rear = mounts.get('mount.origin')
  const front = mounts.get('mount.frontAxle')
  if (rear && front) {
    const direction = front.getWorldPosition(new Vector3()).sub(rear.getWorldPosition(new Vector3()))
    content.rotation.y = -Math.atan2(direction.x, direction.z)
  }
  const original = new Box3().setFromObject(content)
  const center = original.getCenter(new Vector3())
  const size = original.getSize(new Vector3())
  const extent = Math.max(size.x, size.y, size.z)
  if (!extent || !Number.isFinite(extent)) throw new Error('GLB 没有可见几何体')

  // 仅在预览场景中等比取景，下载链接直接返回原始文件。
  const scale = 2.8 / extent
  content.scale.setScalar(scale)
  content.position.set(-center.x * scale, -original.min.y * scale, -center.z * scale)
  model.updateMatrixWorld(true)
  const axlePositions = [rear, front].filter(Boolean).map((axle) => axle.getWorldPosition(new Vector3()))
  return { model, axlePositions }
}

function makeContactShadows(scene) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 128
  const context = canvas.getContext('2d')
  const gradient = context.createRadialGradient(64, 64, 0, 64, 64, 64)
  gradient.addColorStop(0, '#fff')
  gradient.addColorStop(0.28, '#ffffffa0')
  gradient.addColorStop(0.64, '#ffffff36')
  gradient.addColorStop(1, '#ffffff00')
  context.fillStyle = gradient
  context.fillRect(0, 0, 128, 128)
  const map = new CanvasTexture(canvas)
  const geometry = new PlaneGeometry(1, 1)
  const patches = [0.19, 0.38, 0.38].map((opacity) => {
    const material = new MeshBasicMaterial({
      map, opacity, color: 0x262534, transparent: true, depthWrite: false, toneMapped: false,
    })
    const patch = new Mesh(geometry, material)
    patch.rotation.x = -Math.PI / 2
    patch.visible = false
    scene.add(patch)
    return patch
  })
  return {
    place(bounds, axlePositions) {
      const [ambient, ...contacts] = patches
      const center = bounds.getCenter(new Vector3())
      const size = bounds.getSize(new Vector3())
      ambient.position.set(center.x, -0.012, center.z)
      ambient.scale.set(Math.max(1, size.x * 1.8), size.z * 1.28, 1)
      ambient.visible = true
      for (const [i, contact] of contacts.entries()) {
        const axle = axlePositions[i]
        contact.visible = Boolean(axle)
        if (axle) {
          contact.position.set(axle.x, -0.009, axle.z)
          contact.scale.set(0.38, 0.59, 1)
        }
      }
    },
    dispose() {
      patches.forEach(({ material }) => material.dispose())
      map.dispose()
      geometry.dispose()
    },
  }
}

export function createViewer(container, { onInteract, onContextLoss }) {
  const scene = new Scene()
  const camera = new PerspectiveCamera(34, 1, 0.025, 80)
  camera.position.set(-4, 2, 2)

  const renderer = new WebGLRenderer({ alpha: true, antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.6))
  renderer.toneMapping = ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.03
  const canvas = renderer.domElement
  canvas.tabIndex = 0
  canvas.setAttribute('aria-label', '可交互自行车模型，使用方向键平移')
  container.append(canvas)

  const room = new RoomEnvironment()
  const pmrem = new PMREMGenerator(renderer)
  const environment = pmrem.fromScene(room, 0.025)
  scene.environment = environment.texture
  scene.environmentIntensity = 0.95
  room.dispose()
  pmrem.dispose()

  const hemisphere = new HemisphereLight(0xf3f4ff, 0xbdb9b9, 0.65)
  const key = new DirectionalLight(0xfff6ed, 2.3)
  key.position.set(-3, 6, -1.3)
  const fill = new DirectionalLight(0xd9e1ff, 1.25)
  fill.position.set(2, 3, 3)
  scene.add(hemisphere, key, fill)

  const shadows = makeContactShadows(scene)

  const controls = new OrbitControls(camera, canvas)
  controls.enableDamping = true
  controls.dampingFactor = 0.11
  controls.zoomToCursor = true
  controls.minDistance = 0.55
  controls.maxDistance = 34
  controls.maxPolarAngle = Math.PI * 0.91
  controls.autoRotateSpeed = 0.85
  controls.listenToKeyEvents(canvas)
  controls.addEventListener('start', () => markInteraction())
  canvas.addEventListener('keydown', (event) => {
    if (event.key.startsWith('Arrow')) markInteraction()
  })
  canvas.addEventListener('webglcontextlost', onContextLoss)

  const loader = new GLTFLoader()
  let painter
  let model = null
  let bounds = null
  let partBounds = []
  let preset = defaultView
  let dirty = true
  let generation = 0
  let pending
  let lastTime
  controls.addEventListener('change', () => { dirty = true })

  function markInteraction() {
    preset = null
    onInteract()
  }

  function setView(view) {
    if (!bounds) return
    preset = view
    const center = bounds.getCenter(new Vector3())
    const direction = new Vector3(...views[view]).normalize()
    const right = new Vector3(0, 1, 0).cross(direction).normalize()
    const up = new Vector3().crossVectors(direction, right)
    const tanY = Math.tan(camera.fov * Math.PI / 360)
    let distance = 0
    for (const box of partBounds) {
      for (const x of [box.min.x, box.max.x]) {
        for (const y of [box.min.y, box.max.y]) {
          for (const z of [box.min.z, box.max.z]) {
            const point = new Vector3(x, y, z).sub(center)
            const depth = point.dot(direction)
            distance = Math.max(distance, depth + Math.max(
              Math.abs(point.dot(right)) / (tanY * camera.aspect),
              Math.abs(point.dot(up)) / tanY,
            ))
          }
        }
      }
    }
    // 先耗尽拖动残余量，使复位和预设视角可重复。
    controls.enableDamping = false
    const auto = controls.autoRotate
    controls.autoRotate = false
    controls.update()
    controls.target.copy(center)
    camera.position.copy(center).addScaledVector(direction, distance * 1.11)
    controls.update()
    controls.enableDamping = true
    controls.autoRotate = auto
    dirty = true
  }

  function resize() {
    const { clientWidth: width, clientHeight: height } = container
    if (!width || !height) return
    renderer.setSize(width, height, false)
    camera.aspect = width / height
    camera.updateProjectionMatrix()
    if (preset) setView(preset)
    dirty = true
  }

  const observer = new ResizeObserver(resize)
  observer.observe(container)
  resize()

  renderer.setAnimationLoop((time) => {
    const delta = lastTime === undefined ? 0 : Math.min((time - lastTime) / 1000, 0.05)
    lastTime = time
    const moved = controls.update(delta)
    if (dirty || moved) {
      renderer.render(scene, camera)
      dirty = false
    }
  })

  return {
    pickPaint(key, x, y) {
      const rect = canvas.getBoundingClientRect()
      return painter?.pick(key, camera, {
        x: 2 * (x - rect.left) / rect.width - 1,
        y: 1 - 2 * (y - rect.top) / rect.height,
      })
    },
    applyPaint(paint) { painter?.apply(paint) },
    async load(url, onProgress, profile) {
      const id = ++generation
      pending?.abort()
      const controller = new AbortController()
      pending = controller
      try {
        const data = await readModel(url, controller.signal, onProgress)
        if (id !== generation) return false
        onProgress(100)
        const gltf = await loader.parseAsync(data, new URL('.', new URL(url, document.baseURI)).href)
        if (id !== generation) {
          releaseModel(gltf.scene)
          return false
        }
        let next
        try {
          next = prepareModel(gltf)
        } catch (error) {
          releaseModel(gltf.scene)
          throw error
        }
        if (model) {
          painter?.dispose()
          scene.remove(model)
          releaseModel(model)
        }
        model = next.model
        painter = profile && createPaint(model, profile, () => { dirty = true })
        scene.add(model)
        bounds = new Box3().setFromObject(model)
        partBounds = []
        model.traverse((object) => {
          if (object.isMesh && object.geometry.attributes.position.count > 0) {
            partBounds.push(new Box3().setFromObject(object))
          }
        })
        shadows.place(bounds, next.axlePositions)
        setView(defaultView)
        // 首帧绘制后才移除加载图，避免切换时闪烁。
        renderer.render(scene, camera)
        dirty = false
        return true
      } catch (error) {
        if (id !== generation || error.name === 'AbortError') return false
        throw error
      } finally {
        if (pending === controller) pending = undefined
      }
    },
    setView,
    zoom(factor) {
      markInteraction()
      const offset = camera.position.clone().sub(controls.target)
      offset.setLength(Math.min(controls.maxDistance, Math.max(controls.minDistance, offset.length() * factor)))
      camera.position.copy(controls.target).add(offset)
      controls.update()
      dirty = true
    },
    setAutoRotate(enabled) {
      controls.autoRotate = enabled
      if (enabled) preset = null
    },
    dispose() {
      ++generation
      pending?.abort()
      observer.disconnect()
      renderer.setAnimationLoop(null)
      controls.dispose()
      canvas.removeEventListener('webglcontextlost', onContextLoss)
      painter?.dispose()
      releaseModel(model)
      shadows.dispose()
      environment.dispose()
      renderer.dispose()
      canvas.remove()
    },
  }
}
