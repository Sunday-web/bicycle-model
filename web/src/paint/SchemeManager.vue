<script setup>
import { computed, markRaw, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { Check, Download, FolderOpen, Pencil, Save, Trash2, Upload, X } from 'lucide-vue-next'
import { downloadScheme, list, readScheme, remove, save, snapshot } from './library.js'
import { parts, preview } from './schemes.js'

const props = defineProps({ studio: Object, library: Boolean, name: String })
const s = props.studio
const records = shallowRef([])
const dialog = ref()
const field = ref()
const picker = ref()
const title = ref('')
const operation = ref('')
const target = shallowRef()
const busy = ref(false)
const notice = ref('')
const dbError = ref('')
const source = computed(() => records.value.find(x => x.id === s.draft.source))
const current = () => snapshot(s.id, source.value?.name || s.title, s.paint)
const labels = { create: '保存为新方案', update: '更新方案', rename: '重命名', delete: '删除方案', import: '导入方案' }
let timer, closed = false
onBeforeUnmount(() => { closed = true; clearTimeout(timer) })

function notify(text) {
  notice.value = text
  clearTimeout(timer)
  timer = setTimeout(() => { notice.value = '' }, 4000)
}
async function refresh() {
  try {
    records.value = (await list(s.id)).sort((a,b) => b.updated - a.updated)
    dbError.value = ''
  } catch { dbError.value = '无法读取本地方案，请检查浏览器存储权限。仍可导出 JSON。' }
}
watch(() => props.library, () => {
  notice.value = ''
  refresh()
}, { immediate: true })

function show(action, record) {
  target.value = record
  operation.value = action
  title.value = action === 'create' ? (source.value ? source.value.name.slice(0,36) + ' 副本' : s.title + ' ' + (records.value.length+1)) : record.name
  notice.value = ''
  dialog.value.showModal()
  requestAnimationFrame(() => field.value?.select())
}
async function submit() {
  if (busy.value) return
  const action = operation.value
  const item = target.value
  if (action !== 'delete' && !title.value.trim()) return
  busy.value = true
  try {
    if (action === 'delete') {
      await remove(item.id)
      if (source.value?.id === item.id) s.draft = markRaw({ ...s.draft, source: null, title:'自定义' })
    } else {
      const paint = ['rename','import'].includes(action) ? item.paint : s.paint
      const value = snapshot(s.id, title.value.trim(), paint)
      if (action === 'rename' || action === 'update') value.id = item.id
      const id = await save(value)
      if (action === 'import') s.use(paint, value.name, id)
      else if (action !== 'rename' || s.draft.source === id) {
        s.draft = markRaw({ source: id, title:value.name, paint:s.paint })
      }
    }
    await refresh()
    dialog.value?.close()
    notify(action === 'delete' ? '已删除，当前画面保留' : action === 'import' ? '已导入并应用' : '已保存到我的方案')
  } catch { notify('保存失败，请检查可用空间及浏览器存储权限') }
  finally { busy.value = false }
}
async function importFile(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  try {
    const value = await readScheme(file, s.id)
    if (!closed) show('import', value)
  } catch (e) { notify(e.message) }
}
</script>

<template>
  <div class="scheme-manager">
    <p v-if="notice && library && !dialog?.open" class="notice" role="status">{{ notice }}</p>
    <template v-if="library">
      <div class="studio-row library-title">
        <h3>{{ name }} · {{ records.length }} 个方案</h3>
        <input ref="picker" hidden type="file" accept=".json,application/json" @change="importFile">
        <button class="quiet" @click="picker.click()"><Upload />导入 JSON</button>
      </div>
      <div v-if="!records.length" class="empty-shelf">
        <FolderOpen :size="32" />
        <strong>还没有保存的方案</strong>
        <p>调好颜色后保存，或导入此车型的 JSON。</p>
      </div>
      <article v-for="record in records" :key="record.id" class="scheme-card">
        <button class="load-scheme" @click="s.use(record.paint,record.name,record.id);notify('已应用 ' + record.name)">
          <span class="sample">
            <i v-for="(_,key) in parts" :key="key" :style="{background:preview(record.paint[key],key,s.profile)}"></i>
          </span>
          <strong>{{ record.name }}</strong>
          <Check v-if="source?.id === record.id && s.title === record.name" />
        </button>
        <div class="studio-row">
          <button @click="s.use(record.paint,record.name,record.id);notify('已应用 ' + record.name)">应用</button>
          <button aria-label="重命名" title="重命名" @click="show('rename',record)"><Pencil /></button>
          <button aria-label="导出方案" title="导出方案" @click="downloadScheme(record)"><Download /></button>
          <button aria-label="删除方案" title="删除方案" @click="show('delete',record)"><Trash2 /></button>
        </div>
      </article>
      <p class="hint">方案仅保存于当前浏览器和站点。换设备或清除网站数据前，请先导出 JSON。</p>
    </template>
    <p v-if="dbError" role="alert">{{ dbError }}</p>
    <div class="studio-row save-actions">
      <button class="primary" @click="source ? show('update',source) : show('create')">
        <Save />{{ source ? '更新方案' : '保存方案' }}
      </button>
      <button v-if="source" @click="show('create')">另存为</button>
      <button aria-label="导出当前 JSON" title="导出当前 JSON" @click="downloadScheme(current())"><Download />JSON</button>
    </div>
    <p v-if="notice && !library && !dialog?.open" class="notice" role="status">{{ notice }}</p>
    <dialog class="scheme-dialog" ref="dialog" @cancel="busy && $event.preventDefault()">
      <form @submit.prevent="submit">
        <div class="studio-row">
          <strong>{{ labels[operation] }}</strong>
          <button type="button" aria-label="关闭" :disabled="busy" @click="dialog.close()"><X /></button>
        </div>
        <p v-if="operation === 'delete'">确定删除「{{ target?.name }}」吗？删除后无法恢复。</p>
        <label v-else>方案名称
          <input ref="field" v-model="title" type="text" required maxlength="40" autocomplete="off">
        </label>
        <p class="hint">{{ name }} · {{ operation === 'update' ? '将覆盖已保存的配色和贴花' : operation === 'import' ? '导入为新方案并应用' : '仅保存在当前浏览器' }}</p>
        <p v-if="notice && dialog?.open" role="alert">{{ notice }}</p>
        <div class="studio-row">
          <button type="button" :disabled="busy" @click="dialog.close()">取消</button>
          <button type="submit" :class="operation === 'delete' ? 'danger' : 'primary'"
            :disabled="busy || (operation !== 'delete' && !title.trim())">
            {{ operation === 'delete' ? '确认删除' : '确认保存' }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>
