<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch, nextTick } from 'vue'
import {
  ArrowDownToLine, Bike, Box, ChevronDown, CircleAlert, Hand, Layers3, LoaderCircle,
  FolderHeart, Palette, SlidersHorizontal, SplitSquareHorizontal, Maximize, Minimize, Minus, Mouse, Orbit, Plus, RotateCcw,
} from 'lucide-vue-next'
import { brands, defaultModel, models } from './models.js'
import { createViewer, defaultView } from './viewer.js'

import { createStudio } from './paint/studio.js'
import { parts, preview } from './paint/schemes.js'
import PaintEditor from './paint/PaintEditor.vue'
import SchemeManager from './paint/SchemeManager.vue'

const views = [
  { id: 'quarter', label: '前斜视' },
  { id: 'drive', label: '传动侧' },
  { id: 'left', label: '左侧' },
  { id: 'top', label: '俯视' },
]
const model = shallowRef(defaultModel)
const selected = shallowRef(defaultModel.versions[0])
const loadedModelId = ref(null)
const showPoster = computed(() => loadedModelId.value !== model.value.id)
const activeView = ref(defaultView)
const stage = ref()
const surface = ref()
const fullscreen = ref(false)
const expanded = ref(false)
const rotating = ref(false)
const state = ref('loading')
const progress = ref(null)
const error = ref('')
const canMove = computed(() => state.value === 'ready')
const loadingLabel = computed(() => progress.value === 100 ? '正在处理模型…' : `正在加载${selected.value.label}…`)
let viewer
// 每款车的草稿只在当前会话内留存，打印版不挂载漆面编辑器。
const sessions = new Map()
const studio = computed(() => {
  if (selected.value.id !== 'display') return null
  const id = model.value.id
  if (!sessions.has(id)) sessions.set(id, createStudio(id))
  return sessions.get(id)
})
const tab = ref('view')
const tabs = [
  { id:'view', name:'预览', icon:SlidersHorizontal },
  { id:'paint', name:'自定义涂装', icon:Palette },
  { id:'library', name:'我的方案', icon:FolderHeart },
]
const compare = ref(false)
const isCustom = computed(() => studio.value && !studio.value.stock)
function repaint() {
  const s = studio.value
  if (canMove.value && s) viewer?.applyPaint(compare.value ? s.styles[0].paint : s.paint)
}
watch(() => studio.value?.paint, () => {
  compare.value = false
  repaint()
})
watch(compare, repaint)
function setTab(id) {
  tab.value = id
  compare.value = false
  if (id !== 'view' && window.matchMedia('(max-width:810px)').matches) {
    nextTick(() => stage.value?.scrollIntoView({ block:'start' }))
  }
}

const placing = computed(() => tab.value === 'paint' && studio.value?.tool === 'decal' &&
  studio.value.current.decal && !compare.value && canMove.value)
let start
const miss = ref(false)
let missTimer
function beginPlace(event) {
  start = placing.value && event.isPrimary && event.button === 0 ? event : null
}
function place(event) {
  const from = start
  start = null
  if (!from || !placing.value || from.pointerId !== event.pointerId ||
      Math.hypot(from.clientX - event.clientX, from.clientY - event.clientY) > 4) return
  const s = studio.value
  const point = viewer.pickPaint(s.part, event.clientX, event.clientY)
  clearTimeout(missTimer)
  miss.value = !point
  if (!point) {
    missTimer = setTimeout(() => { miss.value = false }, 1800)
    return
  }
  s.edit({ decal: { ...s.current.decal, ...point } })
}

function setAutoRotate(on) {
  rotating.value = on
  viewer?.setAutoRotate(on)
  if (on) activeView.value = null
}

function createPreview() {
  try {
    viewer = createViewer(surface.value, {
      onInteract() {
        activeView.value = null
        setAutoRotate(false)
      },
      onContextLoss(event) {
        event.preventDefault()
        viewer.dispose()
        viewer = undefined
        loadedModelId.value = null
        state.value = 'error'
        error.value = '3D 渲染已中断，请重试。'
      },
    })
    return true
  } catch {
    state.value = 'error'
    error.value = '当前浏览器无法启动 WebGL。仍可下载 GLB。'
    return false
  }
}

function chooseBrand(name) {
  chooseModel(brands.find(brand => brand.name === name).models[0].id)
}

function chooseModel(id) {
  const next = models.find(item => item.id === id)
  if (!next || next === model.value) return
  model.value = next
  chooseVersion(next.versions[0])
}

async function chooseVersion(option) {
  selected.value = option
  compare.value = false
  if (!studio.value) tab.value = 'view'
  document.title = `${model.value.brand} ${model.value.label} · ${option.label} · 3D 模型预览`
  setAutoRotate(false)
  activeView.value = defaultView
  error.value = ''
  progress.value = null
  state.value = 'loading'
  if (!viewer && !createPreview()) return

  try {
    const loaded = await viewer.load(option.url, (value) => {
      if (selected.value === option) progress.value = value
    }, studio.value?.profile)
    if (!loaded || selected.value !== option) return
    loadedModelId.value = model.value.id
    state.value = 'ready'
    repaint()
  } catch {
    if (selected.value !== option) return
    state.value = 'error'
    error.value = `${option.label}加载失败，请重试或下载 GLB。`
  }
}

function applyView(id) {
  setAutoRotate(false)
  activeView.value = id
  viewer?.setView(id)
}

function syncFullscreen() {
  fullscreen.value = document.fullscreenElement === stage.value
}

function setExpanded(on) {
  expanded.value = on
  document.body.classList.toggle('viewer-expanded', on)
}

async function toggleFullscreen() {
  if (expanded.value) {
    setExpanded(false)
  } else if (fullscreen.value) {
    await document.exitFullscreen()
  } else if (stage.value.requestFullscreen) {
    try {
      await stage.value.requestFullscreen()
    } catch {
      setExpanded(true)
    }
  } else {
    setExpanded(true)
  }
}

function onKey(event) {
  if (event.key === 'Escape' && expanded.value) setExpanded(false)
}

onMounted(() => {
  document.addEventListener('fullscreenchange', syncFullscreen)
  window.addEventListener('keydown', onKey)
  chooseVersion(selected.value)
})

onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', syncFullscreen)
  window.removeEventListener('keydown', onKey)
  setExpanded(false)
  clearTimeout(missTimer)
  viewer?.dispose()
})
</script>

<template>
  <header class="topbar">
    <div class="shell topbar-inner">
      <div class="wordmark">
        <span class="wordmark-icon"><Bike :size="22" aria-hidden="true" /></span>
        <span>公路车涂装工作室</span><small>V2.0</small>
      </div>
      <a
        v-if="selected.url"
        class="download"
        :href="selected.url"
        :download="selected.file"
        :aria-label="isCustom ? '下载原版 GLB，不含自定义涂装' : `下载${selected.label} GLB`"
        :title="isCustom ? 'GLB 为原车模型，自定义涂装请导出 JSON' : selected.file"
      >
        <ArrowDownToLine :size="17" aria-hidden="true" />
        <span>{{ isCustom ? '原版 GLB' : '下载 GLB' }}</span>
      </a>
    </div>
  </header>

  <main class="shell">
    <div class="title-row">
      <div class="model-heading" aria-live="polite">
        <h1>{{ model.brand }} {{ model.name }}</h1>
        <span class="spec">{{ model.nickname || (model.size ? model.size + ' 码公路车' : '公路车') }}</span>
      </div>
      <div class="model-picker" role="group" aria-label="车型选择">
        <label>
          <span>品牌</span>
          <select aria-label="品牌" :value="model.brand" @change="chooseBrand($event.target.value)">
            <option v-for="brand in brands" :key="brand.name" :value="brand.name">
              {{ brand.name }}
            </option>
          </select>
          <ChevronDown :size="16" aria-hidden="true" />
        </label>
        <label>
          <span>型号</span>
          <select aria-label="型号" :value="model.id" @change="chooseModel($event.target.value)">
            <optgroup v-for="brand in brands" :key="brand.name" :label="brand.name">
              <option v-for="item in brand.models" :key="item.id" :value="item.id">{{ item.label }}</option>
            </optgroup>
          </select>
          <ChevronDown :size="16" aria-hidden="true" />
        </label>
      </div>
    </div>

    <div class="workbench" :class="{ editing: tab !== 'view' }">
      <section class="viewer-card" aria-label="3D 模型预览">
        <div ref="stage" class="stage" :class="{ expanded }" :data-state="state">
          <img v-if="showPoster && model.poster" :key="model.id" class="poster" :src="model.poster" alt="" fetchpriority="high">
          <div ref="surface" class="surface" :class="{ concealed: showPoster, dimmed: state !== 'ready', placing }"
            @pointerdown.capture="beginPlace" @pointerup.capture="place" @pointercancel="start = null"></div>
          <div v-if="placing && miss" class="pick-hint" role="status">请点在{{ parts[studio.part] }}漆面上</div>

          <div v-if="state !== 'ready'" class="stage-message" role="status">
            <template v-if="state === 'loading'">
              <LoaderCircle :size="20" class="spinner" aria-hidden="true" />
              <span>{{ loadingLabel }}</span>
              <span v-if="progress !== null && progress < 100" class="percentage" aria-hidden="true">{{ progress }}%</span>
            </template>
            <template v-else>
              <CircleAlert :size="20" aria-hidden="true" />
              <span>{{ error }}</span>
              <button class="retry" type="button" @click="chooseVersion(selected)">重试</button>
            </template>
          </div>

          <button v-if="isCustom && canMove" type="button" class="compare" :aria-pressed="compare" @click="compare = !compare">
            <SplitSquareHorizontal :size="16" />{{ compare ? '返回我的涂装' : '对比原车' }}
          </button>
          <button
            class="stage-tool fullscreen"
            type="button"
            :aria-label="fullscreen || expanded ? '退出全屏' : '全屏'"
            :title="fullscreen || expanded ? '退出全屏' : '全屏'"
            @click="toggleFullscreen"
          >
            <Minimize v-if="fullscreen || expanded" :size="19" aria-hidden="true" />
            <Maximize v-else :size="19" aria-hidden="true" />
          </button>
          <div class="zoom-tools" aria-label="缩放">
            <button class="stage-tool" type="button" title="放大" aria-label="放大" :disabled="!canMove" @click="viewer.zoom(0.82)">
              <Plus :size="19" aria-hidden="true" />
            </button>
            <button class="stage-tool" type="button" title="缩小" aria-label="缩小" :disabled="!canMove" @click="viewer.zoom(1.22)">
              <Minus :size="19" aria-hidden="true" />
            </button>
          </div>
        </div>
        <div class="viewer-caption">
          <span class="mouse-hint"><Mouse :size="16" aria-hidden="true" />拖动旋转 <i></i> 滚轮缩放 <i></i> 右键平移</span>
          <span class="touch-hint"><Hand :size="16" aria-hidden="true" />单指旋转 <i></i> 双指捏合缩放 <i></i> 双指拖动平移</span>
          <span class="active-version"><span aria-hidden="true"></span>{{ compare ? '原车' : isCustom ? studio.title : selected.label }}</span>
        </div>
        <div class="paint-presets" v-if="studio" role="group" aria-label="涂装预设">
          <button v-for="item in studio.styles" :key="item.name" type="button"
            :aria-pressed="studio.preset === item.name" :disabled="!canMove"
            @click="studio.use(item.paint,item.name); compare = false">
            <i :style="{ background:preview(item.paint.frame,'frame',studio.profile) }"></i>
            {{ item.name }}
          </button>
        </div>
        <div class="camera-strip" v-if="tab !== 'view'">
          <button v-for="v in views" :key="v.id" :disabled="!canMove" :aria-pressed="activeView===v.id" @click="applyView(v.id)">{{ v.label }}</button>
          <button class="mobile-zoom" aria-label="放大" :disabled="!canMove" @click="viewer.zoom(0.82)"><Plus :size="17" /></button>
          <button class="mobile-zoom" aria-label="缩小" :disabled="!canMove" @click="viewer.zoom(1.22)"><Minus :size="17" /></button>
          <button aria-label="自动旋转" :disabled="!canMove" :aria-pressed="rotating" @click="setAutoRotate(!rotating)"><Orbit :size="17" /></button>
          <button aria-label="复位视角" :disabled="!canMove" @click="applyView(defaultView)"><RotateCcw :size="17" /></button>
        </div>
      </section>

      <aside class="inspector" aria-label="预览设置">
        <nav v-if="studio" class="studio-tabs" aria-label="工作区">
          <button v-for="item in tabs" :key="item.id" :aria-pressed="tab === item.id" @click="setTab(item.id)">
            <component :is="item.icon" :size="16" />{{ item.name }}
          </button>
        </nav>
        <template v-if="studio && tab !== 'view'">
          <PaintEditor v-if="tab === 'paint'" :studio="studio" :key="'editor-'+studio.id" @side="applyView('drive')" />
          <SchemeManager :studio="studio" :key="studio.id" :library="tab === 'library'" :name="model.label" />
        </template>
        <template v-else>
          <fieldset class="inspector-section">
            <legend>模型版本</legend>
            <label v-for="option in model.versions" :key="option.url" class="model-option" :class="{ selected: selected === option }">
              <input
                type="radio"
                name="model-version"
                :value="option.id"
                :checked="selected === option"
                @change="chooseVersion(option)"
              >
              <span class="model-icon">
                <Box v-if="option.id === 'display'" :size="20" aria-hidden="true" />
                <Layers3 v-else :size="20" aria-hidden="true" />
              </span>
              <span class="model-text"><strong>{{ option.label }}</strong><small v-if="option.description">{{ option.id === 'display' && isCustom ? studio.title : option.description }}</small></span>
              <span class="radio-indicator" aria-hidden="true"></span>
            </label>
          </fieldset>

          <section class="inspector-section view-section">
            <h2>预设视角</h2>
            <div class="view-buttons">
              <button
                v-for="view in views"
                :key="view.id"
                type="button"
                :aria-pressed="activeView === view.id"
                :disabled="!canMove"
                @click="applyView(view.id)"
              >{{ view.label }}</button>
            </div>
          </section>

          <section class="inspector-section action-section">
            <h2>视图控制</h2>
            <button
              type="button"
              role="switch"
              class="auto-rotate"
              :aria-checked="rotating"
              :disabled="!canMove"
              @click="setAutoRotate(!rotating)"
            >
              <Orbit :size="18" aria-hidden="true" />自动旋转
              <span class="switch-track" aria-hidden="true"><span></span></span>
            </button>
            <button type="button" class="reset" :disabled="!canMove" @click="applyView(defaultView)">
              <RotateCcw :size="16" aria-hidden="true" />复位视角
            </button>
          </section>
        </template>
      </aside>
    </div>
  </main>
</template>
