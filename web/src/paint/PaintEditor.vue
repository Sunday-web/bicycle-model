<script setup>
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { Undo2, Redo2, RotateCcw, ImagePlus, Type, Trash2, Crosshair } from 'lucide-vue-next'
import { modes, parts, finishes, swatches, makeDecal, preview } from './schemes.js'
import { Color } from 'three'
import { readSticker } from './library.js'

const props = defineProps({ studio: Object })
const emit = defineEmits(['side'])
const s = props.studio
const p = computed(() => s.current)
const decal = computed(() => p.value.decal)
const colorCount = computed(() => ({ zones: 3, split: 2, fade: 2 })[p.value.mode] || 1)
const focus = ref(0)
const upload = ref()
const error = ref('')
let ticket = 0
onBeforeUnmount(() => { ticket++ })
watch([() => s.part, () => s.tool, () => p.value.mode], () => {
  focus.value = 0
  error.value = ''
  ticket++
})
const sliders = [
  ['x', '水平位置', 0,100,0.1,'%'], ['y','垂直位置',0,100,0.1,'%'],
  ['width','宽度',10,400,1,' mm'], ['angle','旋转',-180,180,1,'°'],
]
function setHex(input) {
  const hex = input.value.trim().replace(/^#/,'')
  if (/^[0-9a-f]{6}$/i.test(hex)) s.setColor(focus.value, '#' + hex.toLowerCase())
  input.value = p.value.colors[focus.value].toUpperCase()
}
function changeDecal(key, value) {
  s.edit({ decal: { ...decal.value, [key]: value } }, 'ink' + key)
}
function addDecal(image) {
  ticket++
  const decal = makeDecal(s.profile,s.part,image)
  if (!image) {
    const part = p.value
    const [a,b,c] = part.colors.map(hex => new Color(hex))
    const rad = part.angle * Math.PI / 180
    const dx = Math.cos(rad) * {frame:1.5, fork:0.6, post:0.5, rim:1}[s.part]
    const dy = Math.sin(rad)
    const t = 50 + ((decal.x - 50)*dx + (decal.y - 50)*dy) / (Math.abs(dx)+Math.abs(dy))
    const left = (100 - part.band) * part.pivot / 100
    let bg = a
    if (part.mode === 'split' && t >= part.pivot) bg = b
    if (part.mode === 'zones' && t >= left) bg = t >= left + part.band ? c : b
    if (part.mode === 'fade') bg = a.lerp(b, t < part.pivot ? t/(2*part.pivot) : 0.5+(t-part.pivot)/(200-2*part.pivot))
    if (bg.r*0.213 + bg.g*0.715 + bg.b*0.072 > 0.38 && part.finish !== 'carbon') decal.color = '#18202d'
  }
  s.edit({ decal, marks: !s.profile[s.part].mask })
  emit('side')
}
async function pickImage(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  error.value = ''
  const id = ++ticket
  try {
    const image = await readSticker(file)
    if (id === ticket) addDecal(image)
  } catch (e) { if (id === ticket) error.value = e.message }
}
</script>

<template>
  <div class="paint-editor">
    <div class="studio-row history">
      <span>编辑部件</span>
      <button title="撤销" aria-label="撤销" :disabled="!s.canUndo" @click="s.step(false)"><Undo2 /></button>
      <button title="重做" aria-label="重做" :disabled="!s.canRedo" @click="s.step(true)"><Redo2 /></button>
      <button class="quiet" @click="s.resetPart()">重置部件</button>
    </div>
    <div class="parts" role="group" aria-label="编辑部件">
      <button v-for="(label,key) in parts" :key="key" :aria-pressed="s.part === key" @click="s.part = key">
        <i :style="{ background: preview(s.paint[key], key, s.profile) }"></i>{{ label }}
      </button>
    </div>
    <div class="tools">
      <button :aria-pressed="s.tool === 'color'" @click="s.tool = 'color'">颜色与漆面</button>
      <button :aria-pressed="s.tool === 'decal'" @click="s.tool = 'decal'">文字与贴图{{ decal ? ' •' : '' }}</button>
    </div>

    <template v-if="s.tool === 'color'">
      <div class="segment" role="group" aria-label="配色模式">
        <button v-for="(label,key) in modes" :key="key" :aria-pressed="p.mode === key"
          @click="s.edit(key === 'factory' ? { mode:key, colors:s.styles[0].paint[s.part].colors, marks:!decal } : { mode:key })">{{ label }}</button>
      </div>
      <div class="studio-row colors">
        <button v-for="i in colorCount" :key="i" :style="{ background: p.colors[i-1] }"
          :aria-label="'选择色区' + i" :aria-pressed="focus === i-1" @click="focus=i-1"></button>
        <input class="hex" aria-label="十六进制色值" maxlength="7" :value="p.colors[focus].toUpperCase()"
          @change="setHex($event.target)" @keydown.enter="$event.target.blur()">
        <label class="picker" title="选择自定义颜色">
          <input type="color" aria-label="自定义颜色" :value="p.colors[focus]"
            @input="s.setColor(focus,$event.target.value,'picker'+focus)">
        </label>
      </div>
      <div class="palette">
        <button v-for="c in swatches" :key="c" :aria-label="'应用颜色 ' + c" :title="c"
          :style="{ background:c }" @click="s.setColor(focus,c)"></button>
      </div>
      <template v-if="colorCount > 1">
        <label class="slider">方向<input type="range" min="-180" max="180" :value="p.angle"
          @input="s.edit({angle:+$event.target.value},'angle')"><output>{{ p.angle }}°</output></label>
        <label class="slider">{{ p.mode === 'fade' ? '渐变中点' : '分界位置' }}<input type="range" min="5" max="95"
          :value="p.pivot" @input="s.edit({pivot:+$event.target.value},'pivot')"><output>{{ p.pivot }}%</output></label>
        <label v-if="p.mode === 'zones'" class="slider">中段宽度<input type="range" min="5" max="80" :value="p.band"
          @input="s.edit({band:+$event.target.value},'band')"><output>{{ p.band }}%</output></label>
      </template>
      <h3>表面质感</h3>
      <div class="segment finish" role="group" aria-label="表面质感">
        <button v-for="(label,key) in finishes" :key="key" :aria-pressed="p.finish === key"
          @click="s.edit({ finish:key })"><i :class="key"></i>{{ label }}</button>
      </div>
    </template>

    <template v-else>
      <div class="studio-row insert">
        <button @click="addDecal('')"><Type />添加文字</button>
        <button @click="upload.click()"><ImagePlus />上传图案</button>
        <input ref="upload" type="file" hidden accept="image/png,image/jpeg,image/webp" @change="pickImage">
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <p class="hint">每个部件可放一层文字或图案，左右两侧同步。支持 PNG、JPG、WebP，最大 5 MB。</p>
      <template v-if="decal">
        <p class="place-tip">点击模型的{{ parts[s.part] }}漆面定位，再用滑块微调。</p>
        <div class="studio-row decal-content">
          <img v-if="decal.image" :src="decal.image" alt="自定义贴图">
          <template v-else>
            <input type="text" aria-label="贴花文字" maxlength="32" placeholder="输入文字" :value="decal.text"
              @input="changeDecal('text',$event.target.value)">
            <input type="color" aria-label="文字颜色" :value="decal.color" @input="changeDecal('color',$event.target.value)">
          </template>
          <button aria-label="移除贴花" title="移除贴花" @click="s.edit({ decal:null })"><Trash2 /></button>
        </div>
        <label v-for="[key,name,min,max,step,unit] in sliders" :key="key" class="slider">{{ name }}
          <input type="range" :min="min" :max="max" :step="step" :value="decal[key]"
            @input="changeDecal(key,+$event.target.value)"><output>{{ decal[key] }}{{ unit }}</output>
        </label>
        <button class="quiet" @click="s.edit({decal:{...makeDecal(s.profile,s.part),text:decal.text,image:decal.image,color:decal.color}});emit('side')">
          <Crosshair />回到推荐位置
        </button>
      </template>
    </template>
    <label v-if="s.profile[s.part].mask && (p.mode !== 'factory' || decal)" class="marks">
      <input type="checkbox" :checked="p.marks" @change="s.edit({marks:$event.target.checked})">保留原车标识
    </label>
    <button class="quiet restore" @click="s.reset()"><RotateCcw />恢复原车涂装</button>
  </div>
</template>
