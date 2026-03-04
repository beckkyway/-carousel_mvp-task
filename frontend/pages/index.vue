<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useCarouselStore } from '~/stores/carousel'

const store = useCarouselStore()
const api = useApi()
const {
  carousels,
  selectedCarousel,
  slides,
  loading,
  exportFileUrl,
  lastError,
  generationStatus,
  exportStatus,
  estimatedTokens,
  generationHistory
} = storeToRefs(store)

const step = ref<'list' | 'create' | 'editor' | 'export'>('list')
const createMode = ref<'text' | 'video'>('text')
const activeCardIndex = ref(0)
const inspectorTab = ref<'background' | 'typography' | 'layout' | 'extra'>('background')
const dragSlideId = ref<number | null>(null)
const mobileEditorTab = ref<'slides' | 'preview' | 'design'>('preview')

const listFilters = reactive({
  status: '',
  lang: ''
})

const cardPreviews = reactive<Record<string, { title: string; body: string }>>({})
const selectedExportSlideIds = ref<number[]>([])
const exportFormat = ref<'png' | 'jpg' | 'webp'>('png')
const exportAsZip = ref(true)
const apiKeyInput = ref('')

const createForm = reactive({
  title: 'Новая карусель',
  sourceText: '',
  transcript: '',
  videoUrl: '',
  slidesCount: 8,
  language: 'ru',
  styleHint: 'Экспертный, плотный, с акцентом на результат'
})

const designDraft = reactive({
  template: 'Classic',
  layout: 'text_top',
  tone: 'light',
  background_type: 'color',
  background_color: '#e9ebf2',
  background_asset_url: '',
  background_assets: [] as string[],
  slide_overrides: {} as Record<string, Record<string, any>>,
  padding: 24,
  alignment: 'left',
  darken: false,
  show_header: true,
  show_footer: true,
  header_text: '',
  footer_text: '',
  text_color: '#22252b',
  title_color: null as string | null,
  body_color: null as string | null,
  title_size: 72,
  body_size: 44,
  font_family: 'Manrope, Avenir Next, Segoe UI, sans-serif',
  title_font_family: null as string | null,
  body_font_family: null as string | null,
})

const fontOptions = [
  { label: 'Manrope', value: 'Manrope, Avenir Next, Segoe UI, sans-serif' },
  { label: 'Georgia', value: 'Georgia, serif' },
  { label: 'Arial', value: 'Arial, Helvetica, sans-serif' },
  { label: 'Helvetica', value: 'Helvetica, Arial, sans-serif' },
  { label: 'Times New Roman', value: '"Times New Roman", Times, serif' },
  { label: 'Trebuchet', value: '"Trebuchet MS", Arial, sans-serif' }
]

const draftEditor = reactive({
  title: '',
  body: '',
  footer: ''
})

const presets = ref<Array<{ name: string; settings: Record<string, any> }>>([])
const presetName = ref('')

let slideSaveTimer: ReturnType<typeof setTimeout> | null = null
let designSaveTimer: ReturnType<typeof setTimeout> | null = null

const activeSlide = computed(() => slides.value[activeCardIndex.value] || null)
const titleTooLong = computed(() => draftEditor.title.length > 80)
const bodyTooLong = computed(() => draftEditor.body.length > 520)

const predictedTokens = computed(() => {
  const sourceText = createMode.value === 'text' ? createForm.sourceText : createForm.transcript || createForm.videoUrl
  const charBudget = (sourceText || '').length + (createForm.styleHint || '').length
  return Math.min(12000, 280 + createForm.slidesCount * 160 + Math.max(120, Math.floor(charBudget / 3)))
})

const currentSlideOverride = computed(() => {
  if (!activeSlide.value) return null
  return designDraft.slide_overrides?.[String(activeSlide.value.order)] || null
})

const previewBackground = computed(() => {
  const override = currentSlideOverride.value
  if (override?.background_asset_url) {
    return `url(${override.background_asset_url}) center / cover no-repeat`
  }
  if (designDraft.background_type === 'asset' && designDraft.background_asset_url) {
    return `url(${designDraft.background_asset_url}) center / cover no-repeat`
  }
  if (designDraft.background_type === 'color' && designDraft.background_color) return designDraft.background_color
  return 'linear-gradient(135deg, #eaf0ff 0%, #ddfff6 100%)'
})

const previewTextAlign = computed(() => {
  if (designDraft.alignment === 'center') return 'center'
  if (designDraft.alignment === 'right') return 'right'
  return 'left'
})

const previewTitleSize = computed(() => `${designDraft.title_size}px`)
const previewBodySize = computed(() => `${designDraft.body_size}px`)
const previewPadding = computed(() => `${designDraft.padding}px`)
const previewFontFamily = computed(
  () => designDraft.font_family || 'Manrope, Avenir Next, Segoe UI, sans-serif'
)

const previewTitleColor = computed(() => designDraft.title_color || designDraft.text_color)
const previewBodyColor = computed(() => designDraft.body_color || designDraft.text_color)

const previewJustify = computed(() => {
  if (designDraft.layout === 'text_bottom') return 'space-between'
  if (designDraft.layout === 'center') return 'center'
  return 'flex-start'
})

const loadPresets = () => {
  if (!process.client) return
  const raw = localStorage.getItem('design_presets')
  presets.value = raw ? JSON.parse(raw) : []
}

const savePresets = () => {
  if (!process.client) return
  localStorage.setItem('design_presets', JSON.stringify(presets.value))
}

const saveApiKey = () => {
  if (!process.client) return
  localStorage.setItem('api_key', apiKeyInput.value.trim())
}

const saveCurrentPreset = () => {
  const name = presetName.value.trim()
  if (!name) return
  presets.value.unshift({ name, settings: { ...designDraft } })
  presets.value = presets.value.slice(0, 10)
  savePresets()
  presetName.value = ''
}

const applyPreset = (index: number) => {
  const preset = presets.value[index]
  if (!preset) return
  Object.assign(designDraft, preset.settings)
}

watch(
  () => selectedCarousel.value?.design_settings,
  (settings) => {
    if (!settings) return
    const { slide_overrides, background_assets, ...rest } = settings as any
    Object.assign(designDraft, rest)
    if (slide_overrides !== undefined) designDraft.slide_overrides = slide_overrides
    if (background_assets !== undefined) designDraft.background_assets = background_assets
    if (!designDraft.header_text) designDraft.header_text = selectedCarousel.value?.title || ''
    if (!designDraft.footer_text) designDraft.footer_text = activeSlide.value?.footer || ''
  },
  { immediate: true, deep: true }
)

watch(
  () => activeSlide.value,
  (slide) => {
    draftEditor.title = slide?.title || ''
    draftEditor.body = slide?.body || ''
    draftEditor.footer = slide?.footer || ''
    if (!designDraft.footer_text) designDraft.footer_text = slide?.footer || ''
  },
  { immediate: true }
)

watch(
  () => slides.value,
  (value) => {
    selectedExportSlideIds.value = value.map((item) => item.id)
  },
  { immediate: true }
)

watch(
  () => [draftEditor.title, draftEditor.body, draftEditor.footer],
  () => {
    if (step.value !== 'editor' || !activeSlide.value) return
    if (slideSaveTimer) clearTimeout(slideSaveTimer)
    slideSaveTimer = setTimeout(async () => {
      await saveSlide()
    }, 900)
  }
)

watch(
  () => [
    designDraft.template,
    designDraft.layout,
    designDraft.tone,
    designDraft.background_type,
    designDraft.background_color,
    designDraft.background_asset_url,
    designDraft.background_assets,
    designDraft.padding,
    designDraft.alignment,
    designDraft.darken,
    designDraft.show_header,
    designDraft.show_footer,
    designDraft.header_text,
    designDraft.footer_text,
    designDraft.text_color,
    designDraft.title_color,
    designDraft.body_color,
    designDraft.title_size,
    designDraft.body_size,
    designDraft.font_family,
    designDraft.title_font_family,
    designDraft.body_font_family,
  ],
  () => {
    if (step.value !== 'editor') return
    if (designSaveTimer) clearTimeout(designSaveTimer)
    designSaveTimer = setTimeout(async () => {
      await saveDesign()
    }, 1200)
  }
)

watch(
  () => designDraft.slide_overrides,
  () => {
    if (step.value !== 'editor') return
    if (designSaveTimer) clearTimeout(designSaveTimer)
    designSaveTimer = setTimeout(async () => {
      await saveDesign()
    }, 1200)
  },
  { deep: true }
)

watch(
  () => slides.value.length,
  (count) => {
    if (count === 0) {
      activeCardIndex.value = 0
      return
    }
    if (activeCardIndex.value > count - 1) activeCardIndex.value = count - 1
  }
)

const loadCardPreviews = async () => {
  await Promise.all(
    carousels.value.map(async (carousel) => {
      try {
        const { data } = await api.get(`/carousels/${carousel.id}/slides`)
        const first = data?.[0]
        cardPreviews[carousel.id] = { title: first?.title || '', body: first?.body || '' }
      } catch {
        cardPreviews[carousel.id] = { title: '', body: '' }
      }
    })
  )
}

const loadList = async () => {
  await store.loadCarousels({
    status: listFilters.status || undefined,
    lang: listFilters.lang || undefined
  })
  await loadCardPreviews()
}

onMounted(async () => {
  if (process.client) apiKeyInput.value = localStorage.getItem('api_key') || ''
  loadPresets()
  await loadList()
  if (selectedCarousel.value) {
    await store.estimateGenerationTokens()
  }
})

const statusBadgeClass = (status: string) => {
  if (status === 'ready' || status === 'done') return 'bg-emerald-100 text-emerald-700'
  if (status === 'generating' || status === 'running') return 'bg-amber-100 text-amber-700'
  if (status === 'failed') return 'bg-red-100 text-red-700'
  return 'bg-slate-100 text-slate-600'
}

const openCreate = () => {
  step.value = 'create'
}

const openCarousel = async (id: string) => {
  await store.selectCarousel(id)
  await store.estimateGenerationTokens()
  step.value = 'editor'
}

const createDraft = async () => {
  const sourcePayload =
    createMode.value === 'text'
      ? { text: createForm.sourceText }
      : {
          transcript: createForm.transcript,
          video_url: createForm.videoUrl
        }

  const created = await store.createCarousel({
    title: createForm.title,
    source_type: createMode.value,
    source_payload: sourcePayload,
    slides_count: createForm.slidesCount,
    language: createForm.language,
    style_hint: createForm.styleHint
  })
  await store.selectCarousel(created.id)
  await store.estimateGenerationTokens()
  await loadList()
  step.value = 'editor'
}

const createAndGenerate = async () => {
  await createDraft()
  const status = await store.generate()
  step.value = status === 'done' ? 'editor' : 'create'
  await loadList()
}

const runGeneration = async () => {
  if (designSaveTimer) { clearTimeout(designSaveTimer); designSaveTimer = null }
  await saveDesign()
  const status = await store.generate()
  if (status === 'done') {
    await store.estimateGenerationTokens()
    await loadList()
  }
}

const saveSlide = async () => {
  if (!activeSlide.value) return
  await store.updateSlide(activeSlide.value.id, {
    title: draftEditor.title,
    body: draftEditor.body,
    footer: draftEditor.footer
  })
}

const saveDesign = async () => {
  if (!selectedCarousel.value) return
  await store.saveDesign({ ...designDraft, apply_to_all: true })
}

const photoGalleryUploading = ref(false)

const onUploadBackground = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  const url = await store.uploadBackground(file)
  designDraft.background_type = 'asset'
  designDraft.background_asset_url = url
}

const uploadPhotoToGallery = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  if (designDraft.background_assets.length >= 10) {
    alert('Максимум 10 фото')
    return
  }
  photoGalleryUploading.value = true
  try {
    const url = await store.uploadBackground(file)
    designDraft.background_assets = [...designDraft.background_assets, url]
  } finally {
    photoGalleryUploading.value = false
    target.value = ''
  }
}

const assignPhotoToSlide = (photoUrl: string) => {
  if (!activeSlide.value) return
  const key = String(activeSlide.value.order)
  designDraft.slide_overrides = {
    ...designDraft.slide_overrides,
    [key]: { background_type: 'asset', background_asset_url: photoUrl }
  }
}

const removeSlidePhoto = () => {
  if (!activeSlide.value) return
  const key = String(activeSlide.value.order)
  const overrides = { ...designDraft.slide_overrides }
  delete overrides[key]
  designDraft.slide_overrides = overrides
}

const removePhotoFromGallery = (photoUrl: string) => {
  designDraft.background_assets = designDraft.background_assets.filter((u) => u !== photoUrl)
  const overrides = { ...designDraft.slide_overrides }
  for (const key of Object.keys(overrides)) {
    if (overrides[key]?.background_asset_url === photoUrl) delete overrides[key]
  }
  designDraft.slide_overrides = overrides
}

const onUploadVideo = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  const url = await store.uploadVideo(file)
  createForm.videoUrl = url
}

const runExport = async () => {
  const url = await store.createExport({
    format: exportFormat.value,
    slide_ids: selectedExportSlideIds.value,
    as_zip: exportAsZip.value
  })
  if (url) step.value = 'export'
}

const downloadAll = () => {
  if (exportFileUrl.value) window.open(exportFileUrl.value, '_blank')
}

const setCard = (index: number) => {
  activeCardIndex.value = Math.max(0, Math.min(index, slides.value.length - 1))
}

const toggleExportSlide = (id: number, checked: boolean) => {
  if (checked) {
    if (!selectedExportSlideIds.value.includes(id)) selectedExportSlideIds.value.push(id)
  } else {
    selectedExportSlideIds.value = selectedExportSlideIds.value.filter((item) => item !== id)
  }
}

const onToggleExportSlide = (id: number, event: Event) => {
  const target = event.target as HTMLInputElement
  toggleExportSlide(id, !!target.checked)
}

const onDragStart = (id: number) => {
  dragSlideId.value = id
}

const onDropSlide = async (targetId: number) => {
  if (!dragSlideId.value || dragSlideId.value === targetId) return
  const items = [...slides.value]
  const from = items.findIndex((item) => item.id === dragSlideId.value)
  const to = items.findIndex((item) => item.id === targetId)
  if (from < 0 || to < 0) return
  const [moved] = items.splice(from, 1)
  items.splice(to, 0, moved)
  const payload = items.map((item, idx) => ({ id: item.id, order: idx + 1 }))
  await store.reorderSlides(payload)
  dragSlideId.value = null
}
</script>

<template>
  <main class="min-h-screen p-4 lg:p-6">
    <div class="mx-auto flex w-full max-w-[1480px] flex-col gap-4 lg:flex-row">
      <TrendseeSidebar class="lg:sticky lg:top-6 lg:h-[calc(100vh-3rem)]" />

      <section class="flex-1 rounded-3xl border border-[var(--stroke-soft)] bg-[var(--bg-surface)] p-4 shadow-[0_26px_50px_rgba(57,80,255,0.08)] lg:p-5">
        <header class="mb-4 rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] px-4 py-3">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Карусели / MVP</div>
              <h1 class="font-display text-xl font-bold text-[var(--ink-900)] lg:text-2xl">Генерация + редактор</h1>
            </div>
            <div class="flex flex-wrap items-center justify-end gap-2 text-xs lg:text-sm">
              <input v-model="apiKeyInput" class="hidden sm:block w-[180px] rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2" placeholder="X-API-Key" />
              <button class="hidden sm:block rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2 font-semibold" @click="saveApiKey">Ключ</button>
              <button class="rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2 font-semibold text-[var(--ink-700)]" @click="step = 'list'">Мои</button>
              <button class="rounded-xl bg-[var(--brand-600)] px-3 py-2 font-semibold text-white" @click="openCreate">Создать</button>
              <button v-if="step === 'editor'" class="rounded-xl bg-emerald-600 px-3 py-2 font-semibold text-white" :disabled="loading" @click="runExport">
                {{ loading && exportStatus !== 'done' ? 'Экспорт…' : 'Экспорт' }}
              </button>
            </div>
          </div>
        </header>

        <div v-if="step === 'list'" class="min-h-[700px]">
          <div class="mb-4 flex flex-wrap items-center gap-2 rounded-xl border border-[var(--stroke-soft)] bg-white p-3">
            <select v-model="listFilters.status" class="rounded-lg border border-[var(--stroke-soft)] px-3 py-2 text-sm">
              <option value="">Все статусы</option>
              <option value="draft">draft</option>
              <option value="generating">generating</option>
              <option value="ready">ready</option>
              <option value="failed">failed</option>
            </select>
            <select v-model="listFilters.lang" class="rounded-lg border border-[var(--stroke-soft)] px-3 py-2 text-sm">
              <option value="">Все языки</option>
              <option value="ru">RU</option>
              <option value="en">EN</option>
              <option value="fr">FR</option>
            </select>
            <button class="rounded-lg bg-[var(--brand-600)] px-4 py-2 text-sm font-semibold text-white" @click="loadList">Применить</button>
          </div>

          <div class="grid gap-3 grid-cols-1 sm:grid-cols-2 xl:grid-cols-3">
            <article v-for="carousel in carousels" :key="carousel.id" class="rounded-2xl border border-[var(--stroke-soft)] bg-white p-4">
              <div class="mb-2 flex items-center justify-between gap-2">
                <h3 class="line-clamp-1 font-semibold text-[var(--ink-900)]">{{ carousel.title }}</h3>
                <span class="rounded-full px-2 py-1 text-xs font-semibold" :class="statusBadgeClass(carousel.status)">{{ carousel.status }}</span>
              </div>
              <div class="mb-2 text-xs text-[var(--ink-500)]">{{ new Date(carousel.created_at).toLocaleString() }}</div>
              <div class="mb-3 aspect-[4/5] overflow-hidden rounded-xl bg-gradient-to-br from-[var(--brand-100)] to-slate-100 relative flex flex-col justify-between p-3">
                <div class="text-[9px] font-semibold uppercase tracking-[0.1em] opacity-50 truncate">{{ carousel.title }}</div>
                <div v-if="cardPreviews[carousel.id]?.title" class="flex flex-col gap-1.5">
                  <div class="text-[11px] font-bold leading-tight line-clamp-3 text-[var(--ink-900)]">{{ cardPreviews[carousel.id].title }}</div>
                  <div class="text-[10px] leading-snug line-clamp-4 text-[var(--ink-600)] opacity-80">{{ cardPreviews[carousel.id].body }}</div>
                </div>
                <div v-else class="text-[10px] text-[var(--ink-400)] italic">Нет слайдов</div>
                <div class="text-[9px] opacity-40">1/{{ carousel.slides_count }}</div>
              </div>
              <div class="mb-3 flex items-center gap-2 text-xs text-[var(--ink-500)]">
                <span class="rounded-full bg-[var(--bg-muted)] px-2 py-1">{{ carousel.language.toUpperCase() }}</span>
                <span class="rounded-full bg-[var(--bg-muted)] px-2 py-1">{{ carousel.slides_count }} слайдов</span>
              </div>
              <div class="flex gap-2">
                <button class="flex-1 rounded-lg border border-[var(--stroke-soft)] px-3 py-2 text-sm" @click="openCarousel(carousel.id)">Открыть</button>
                <button class="flex-1 rounded-lg bg-[var(--brand-600)] px-3 py-2 text-sm font-semibold text-white" @click="openCarousel(carousel.id)">Продолжить</button>
              </div>
            </article>
          </div>
        </div>

        <div v-else-if="step === 'create'" class="mx-auto max-w-4xl py-2">
          <h2 class="font-display text-3xl font-bold text-[var(--ink-900)]">Создание карусели</h2>
          <p class="mt-2 text-[var(--ink-500)]">Источник: текст или видео (транскрипт/ссылка).</p>

          <div class="mt-5 grid gap-4 lg:grid-cols-[1fr_300px]">
            <div class="rounded-2xl border border-[var(--stroke-soft)] bg-white p-4">
              <div class="mb-3 flex flex-wrap gap-2">
                <button class="rounded-full px-4 py-2 text-sm font-semibold" :class="createMode === 'text' ? 'bg-[var(--brand-100)] text-[var(--brand-600)]' : 'bg-[var(--bg-muted)] text-[var(--ink-700)]'" @click="createMode = 'text'">Из текста</button>
                <button class="rounded-full px-4 py-2 text-sm font-semibold" :class="createMode === 'video' ? 'bg-[var(--brand-100)] text-[var(--brand-600)]' : 'bg-[var(--bg-muted)] text-[var(--ink-700)]'" @click="createMode = 'video'">Из видео</button>
              </div>

              <textarea v-if="createMode === 'text'" v-model="createForm.sourceText" rows="12" class="w-full rounded-2xl border border-[var(--stroke-soft)] bg-[#fcfdff] p-3 text-sm" placeholder="Вставьте исходный текст..." />
              <div v-else class="space-y-3">
                <input v-model="createForm.videoUrl" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-[#fcfdff] px-3 py-2 text-sm" placeholder="Ссылка на видео" />
                <input type="file" accept="video/*" class="w-full text-sm" @change="onUploadVideo" />
                <textarea v-model="createForm.transcript" rows="9" class="w-full rounded-2xl border border-[var(--stroke-soft)] bg-[#fcfdff] p-3 text-sm" placeholder="Транскрипт (опционально, но повышает качество)" />
              </div>
            </div>

            <div class="rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-4">
              <label class="mb-2 block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Заголовок</label>
              <input v-model="createForm.title" class="mb-3 w-full rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2 text-sm" />

              <label class="mb-2 block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Кол-во слайдов</label>
              <input v-model.number="createForm.slidesCount" min="6" max="10" type="number" class="mb-3 w-full rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2 text-sm" />

              <label class="mb-2 block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Язык</label>
              <select v-model="createForm.language" class="mb-3 w-full rounded-xl border border-[var(--stroke-soft)] bg-white px-3 py-2 text-sm">
                <option value="ru">RU</option>
                <option value="en">EN</option>
                <option value="fr">FR</option>
              </select>

              <label class="mb-2 block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Style hint</label>
              <textarea v-model="createForm.styleHint" rows="4" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-3 text-sm" />
            </div>
          </div>

          <div class="mt-4 rounded-xl border border-[var(--stroke-soft)] bg-white px-4 py-3 text-sm text-[var(--ink-700)]">Оценка списания: <span class="font-bold">{{ estimatedTokens ?? predictedTokens }} токенов</span></div>

          <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
            <p v-if="lastError" class="text-sm text-[var(--danger-600)]">{{ lastError }}</p>
            <p v-else class="text-sm text-[var(--ink-500)]">Генерация выполняется асинхронно: queued → running → done/failed.</p>
            <div class="flex gap-2">
              <button class="rounded-xl border border-[var(--stroke-soft)] bg-white px-4 py-2.5 text-sm font-semibold" :disabled="loading" @click="createDraft">Создать черновик</button>
              <button class="rounded-xl bg-[var(--brand-600)] px-4 py-2.5 text-sm font-semibold text-white" :disabled="loading" @click="createAndGenerate">{{ loading ? 'Генерация...' : 'Создать и сгенерировать' }}</button>
            </div>
          </div>
        </div>

        <div v-else-if="step === 'editor'" class="flex min-h-[700px] flex-col gap-4">
          <div class="flex xl:hidden gap-1 rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-1">
            <button class="flex-1 rounded-xl py-2 text-sm font-semibold transition-colors" :class="mobileEditorTab === 'slides' ? 'bg-white text-[var(--ink-900)] shadow-sm' : 'text-[var(--ink-500)]'" @click="mobileEditorTab = 'slides'">Слайды</button>
            <button class="flex-1 rounded-xl py-2 text-sm font-semibold transition-colors" :class="mobileEditorTab === 'preview' ? 'bg-white text-[var(--ink-900)] shadow-sm' : 'text-[var(--ink-500)]'" @click="mobileEditorTab = 'preview'">Превью</button>
            <button class="flex-1 rounded-xl py-2 text-sm font-semibold transition-colors" :class="mobileEditorTab === 'design' ? 'bg-white text-[var(--ink-900)] shadow-sm' : 'text-[var(--ink-500)]'" @click="mobileEditorTab = 'design'">Дизайн</button>
          </div>
          <div class="grid flex-1 gap-4 xl:grid-cols-[240px_1fr_360px]">
          <div class="rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-3" :class="mobileEditorTab !== 'slides' ? 'hidden xl:block' : ''">
            <div class="mb-2 flex items-center justify-between">
              <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Слайды (drag & drop)</div>
              <button class="rounded-lg border border-[var(--stroke-soft)] bg-white px-2 py-1 text-xs" :disabled="loading" @click="runGeneration">Re-generate</button>
            </div>
            <div class="mb-2 text-xs text-[var(--ink-500)]">Списывается: {{ estimatedTokens ?? '...' }} токенов</div>
            <div class="mb-2 flex items-center gap-2 text-xs">
              <span class="rounded-full px-2 py-1" :class="statusBadgeClass(generationStatus || selectedCarousel?.status || 'draft')">Generation: {{ generationStatus || selectedCarousel?.status || 'draft' }}</span>
            </div>
            <div class="max-h-[220px] space-y-2 overflow-y-auto pr-1">
              <button
                v-for="(slide, idx) in slides"
                :key="slide.id"
                class="w-full rounded-xl border px-3 py-2 text-left text-sm"
                :class="idx === activeCardIndex ? 'border-[var(--brand-500)] bg-white' : 'border-[var(--stroke-soft)] bg-white/70'"
                draggable="true"
                @dragstart="onDragStart(slide.id)"
                @dragover.prevent
                @drop="onDropSlide(slide.id)"
                @click="setCard(idx)"
              >
                <div class="mb-1 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Слайд {{ idx + 1 }}</div>
                <div class="line-clamp-2 font-semibold">{{ slide.title || 'Без названия' }}</div>
              </button>
            </div>

            <div class="mt-3 rounded-xl border border-[var(--stroke-soft)] bg-white p-3">
              <div class="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">История генераций</div>
              <div class="max-h-[120px] space-y-1 overflow-auto text-xs">
                <div v-for="item in generationHistory.slice(0, 6)" :key="item.id" class="flex items-center justify-between rounded-md bg-[var(--bg-muted)] px-2 py-1">
                  <span>#{{ item.id }} {{ item.status }}</span>
                  <span>{{ item.tokens_spent }} tok</span>
                </div>
              </div>
            </div>

            <div class="mt-3 space-y-2 rounded-xl border border-[var(--stroke-soft)] bg-white p-3">
              <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Редактирование текста</div>
              <input v-model="draftEditor.title" class="w-full rounded-lg border border-[var(--stroke-soft)] px-2 py-1.5 text-sm" placeholder="Title" />
              <textarea v-model="draftEditor.body" rows="6" class="w-full rounded-lg border border-[var(--stroke-soft)] p-2 text-sm" placeholder="Body" />
              <input v-model="draftEditor.footer" class="w-full rounded-lg border border-[var(--stroke-soft)] px-2 py-1.5 text-sm" placeholder="Footer" />
              <div class="text-[11px]" :class="titleTooLong ? 'text-red-600' : 'text-[var(--ink-500)]'">Заголовок: {{ draftEditor.title.length }}/80</div>
              <div class="text-[11px]" :class="bodyTooLong ? 'text-red-600' : 'text-[var(--ink-500)]'">Текст: {{ draftEditor.body.length }}/520</div>
              <button class="w-full rounded-lg bg-[var(--brand-600)] px-3 py-2 text-sm font-semibold text-white" @click="saveSlide">Сохранить слайд</button>
            </div>
          </div>

          <div class="flex flex-col gap-3 rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-3" :class="mobileEditorTab !== 'preview' ? 'hidden xl:flex' : ''">
            <div class="flex items-center justify-between">
              <div>
                <h3 class="font-display text-lg font-semibold text-[var(--ink-900)]">Предпросмотр</h3>
                <p class="text-xs text-[var(--ink-500)]">1080×1350 (4:5)</p>
              </div>
              <div class="flex gap-2">
                <button class="rounded-full border border-[var(--stroke-soft)] bg-white px-3 py-1 text-sm" @click="setCard(activeCardIndex - 1)">‹</button>
                <button class="rounded-full border border-[var(--stroke-soft)] bg-white px-3 py-1 text-sm" @click="setCard(activeCardIndex + 1)">›</button>
              </div>
            </div>

            <div class="grid flex-1 place-content-center rounded-2xl border border-dashed border-[var(--stroke-soft)] bg-[#f7f9ff] p-4">
              <div class="relative overflow-hidden rounded-[26px] border border-black/5 shadow-[0_24px_40px_rgba(16,23,51,0.18)]" style="width: 290px; height: 362px;">
                <article class="absolute top-0 left-0 overflow-hidden" style="width: 1080px; height: 1350px; transform: scale(0.2685); transform-origin: top left;" :style="{ background: previewBackground, color: designDraft.text_color, padding: previewPadding, fontFamily: previewFontFamily }">
                  <div v-if="designDraft.darken" class="pointer-events-none absolute inset-0 bg-black/25"></div>
                  <div class="relative z-10 flex h-full flex-col" :style="{ justifyContent: previewJustify, textAlign: previewTextAlign }">
                    <div v-if="designDraft.show_header" class="mb-3 flex items-center justify-between font-semibold uppercase opacity-80" style="font-size: 34px; letter-spacing: 0.08em;">
                      <span>{{ designDraft.header_text || selectedCarousel?.title || 'Карусель' }}</span>
                      <span>{{ activeCardIndex + 1 }}/{{ slides.length }}</span>
                    </div>
                    <div>
                      <h4 class="mb-3 font-display font-bold leading-[1.03]" :style="{ fontSize: previewTitleSize, color: previewTitleColor }">{{ activeSlide?.title || 'Заголовок слайда' }}</h4>
                      <p class="whitespace-pre-wrap leading-[1.2]" :style="{ fontSize: previewBodySize, color: previewBodyColor }">{{ activeSlide?.body || 'Текст слайда появится после генерации.' }}</p>
                    </div>
                    <p v-if="designDraft.show_footer" class="mt-auto pt-4 opacity-85" style="font-size: 30px;">{{ designDraft.footer_text || activeSlide?.footer || '© trendsee' }}</p>
                  </div>
                </article>
              </div>
            </div>

            <div class="rounded-xl border border-[var(--stroke-soft)] bg-white p-3 text-xs text-[var(--ink-500)]">Экспорт: <span class="font-semibold">{{ exportStatus || 'idle' }}</span></div>
          </div>

          <aside class="rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-3" :class="mobileEditorTab !== 'design' ? 'hidden xl:block' : ''">
            <div class="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Настройки дизайна + presets</div>
            <div class="mb-3 flex gap-2">
              <input v-model="presetName" class="flex-1 rounded-lg border border-[var(--stroke-soft)] px-2 py-1 text-xs" placeholder="Имя пресета" />
              <button class="rounded-lg bg-[var(--brand-600)] px-2 py-1 text-xs font-semibold text-white" @click="saveCurrentPreset">Save</button>
            </div>
            <div class="mb-3 flex flex-wrap gap-1">
              <button v-for="(item, idx) in presets" :key="`${item.name}-${idx}`" class="rounded-full border border-[var(--stroke-soft)] bg-white px-2 py-1 text-[11px]" @click="applyPreset(idx)">{{ item.name }}</button>
            </div>

            <div class="mb-3 grid grid-cols-2 gap-2 text-xs font-semibold">
              <button class="rounded-lg px-2 py-2" :class="inspectorTab === 'background' ? 'bg-[var(--brand-600)] text-white' : 'bg-white text-[var(--ink-700)]'" @click="inspectorTab = 'background'">Фон</button>
              <button class="rounded-lg px-2 py-2" :class="inspectorTab === 'typography' ? 'bg-[var(--brand-600)] text-white' : 'bg-white text-[var(--ink-700)]'" @click="inspectorTab = 'typography'">Текст</button>
              <button class="rounded-lg px-2 py-2" :class="inspectorTab === 'layout' ? 'bg-[var(--brand-600)] text-white' : 'bg-white text-[var(--ink-700)]'" @click="inspectorTab = 'layout'">Макет</button>
              <button class="rounded-lg px-2 py-2" :class="inspectorTab === 'extra' ? 'bg-[var(--brand-600)] text-white' : 'bg-white text-[var(--ink-700)]'" @click="inspectorTab = 'extra'">Дополнительно</button>
            </div>

            <div v-if="inspectorTab === 'background'" class="space-y-3">
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Шаблон</label>
              <select v-model="designDraft.template" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-2 text-sm">
                <option value="Classic">Classic</option>
                <option value="Bold">Bold</option>
                <option value="Minimal">Minimal</option>
              </select>
              <div class="grid grid-cols-2 gap-2 text-sm">
                <button class="rounded-lg px-3 py-2" :class="designDraft.background_type === 'color' ? 'bg-[var(--brand-100)] text-[var(--brand-600)]' : 'bg-white'" @click="designDraft.background_type = 'color'">Цвет</button>
                <button class="rounded-lg px-3 py-2" :class="designDraft.background_type === 'asset' ? 'bg-[var(--brand-100)] text-[var(--brand-600)]' : 'bg-white'" @click="designDraft.background_type = 'asset'">Глобальное фото</button>
              </div>
              <input v-model="designDraft.background_color" type="color" class="h-8 w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-1" />
              <div class="text-xs text-[var(--ink-500)]">Глобальный фон (для всех слайдов)</div>
              <input type="file" accept="image/*" class="w-full text-xs" @change="onUploadBackground" />

              <div class="rounded-xl border border-[var(--stroke-soft)] bg-white p-2.5 space-y-2">
                <div class="flex items-center justify-between">
                  <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Фото по слайдам ({{ designDraft.background_assets.length }}/10)</div>
                  <span v-if="photoGalleryUploading" class="text-[10px] text-[var(--brand-600)]">Загрузка...</span>
                </div>

                <label v-if="designDraft.background_assets.length < 10" class="flex cursor-pointer items-center justify-center gap-1 rounded-lg border-2 border-dashed border-[var(--stroke-soft)] py-2 text-xs text-[var(--ink-500)] hover:border-[var(--brand-500)] hover:text-[var(--brand-600)]">
                  <span>+ Добавить фото</span>
                  <input type="file" accept="image/*" class="hidden" :disabled="photoGalleryUploading" @change="uploadPhotoToGallery" />
                </label>

                <div v-if="designDraft.background_assets.length > 0" class="grid grid-cols-3 gap-1">
                  <div v-for="(photoUrl, idx) in designDraft.background_assets" :key="idx" class="group relative">
                    <img :src="photoUrl" class="aspect-square w-full rounded-lg object-cover" />
                    <div class="absolute inset-0 hidden flex-col items-center justify-center gap-1 rounded-lg bg-black/55 group-hover:flex">
                      <button class="rounded bg-white/90 px-1.5 py-1 text-[10px] font-semibold text-[var(--ink-900)] leading-tight text-center" @click="assignPhotoToSlide(photoUrl)">
                        Слайд {{ activeSlide?.order }}
                      </button>
                    </div>
                    <button class="absolute right-0.5 top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-white text-[10px] leading-none opacity-0 group-hover:opacity-100" @click="removePhotoFromGallery(photoUrl)">×</button>
                  </div>
                </div>

                <div v-if="currentSlideOverride?.background_asset_url" class="flex items-center justify-between rounded-lg bg-emerald-50 px-2 py-1.5 text-xs">
                  <span class="text-emerald-700 font-semibold">Слайд {{ activeSlide?.order }}: назначено фото</span>
                  <button class="text-red-500 hover:text-red-700 font-semibold" @click="removeSlidePhoto">Убрать</button>
                </div>
                <div v-else-if="activeSlide" class="rounded-lg bg-[var(--bg-muted)] px-2 py-1.5 text-[11px] text-[var(--ink-500)]">
                  Слайд {{ activeSlide?.order }}: глобальный фон
                </div>
              </div>
            </div>

            <div v-else-if="inspectorTab === 'typography'" class="space-y-3">
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Общий шрифт</label>
              <select v-model="designDraft.font_family" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-2 text-sm">
                <option v-for="font in fontOptions" :key="font.value" :value="font.value">{{ font.label }}</option>
              </select>
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Размер заголовка: {{ designDraft.title_size }}</label>
              <input v-model.number="designDraft.title_size" type="range" min="32" max="140" class="w-full" />
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Размер текста: {{ designDraft.body_size }}</label>
              <input v-model.number="designDraft.body_size" type="range" min="18" max="80" class="w-full" />
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Общий цвет текста</label>
              <input v-model="designDraft.text_color" type="color" class="h-8 w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-1" />

              <div class="rounded-xl border border-[var(--stroke-soft)] bg-white p-2.5 space-y-2.5">
                <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Заголовок отдельно</div>
                <div class="grid grid-cols-[1fr_auto] items-center gap-1">
                  <label class="text-xs text-[var(--ink-700)]">Цвет</label>
                  <button class="text-[10px] text-[var(--ink-400)] hover:text-[var(--brand-600)]" @click="designDraft.title_color = null">сброс</button>
                </div>
                <input
                  :value="designDraft.title_color || designDraft.text_color"
                  type="color"
                  class="h-8 w-full rounded-lg border border-[var(--stroke-soft)] p-1"
                  @input="(e) => { designDraft.title_color = (e.target as HTMLInputElement).value }"
                />
                <label class="block text-xs text-[var(--ink-700)]">Шрифт</label>
                <select v-model="designDraft.title_font_family" class="w-full rounded-lg border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-1.5 text-xs">
                  <option :value="null">Как общий</option>
                  <option v-for="font in fontOptions" :key="font.value" :value="font.value">{{ font.label }}</option>
                </select>
              </div>

              <div class="rounded-xl border border-[var(--stroke-soft)] bg-white p-2.5 space-y-2.5">
                <div class="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Основной текст отдельно</div>
                <div class="grid grid-cols-[1fr_auto] items-center gap-1">
                  <label class="text-xs text-[var(--ink-700)]">Цвет</label>
                  <button class="text-[10px] text-[var(--ink-400)] hover:text-[var(--brand-600)]" @click="designDraft.body_color = null">сброс</button>
                </div>
                <input
                  :value="designDraft.body_color || designDraft.text_color"
                  type="color"
                  class="h-8 w-full rounded-lg border border-[var(--stroke-soft)] p-1"
                  @input="(e) => { designDraft.body_color = (e.target as HTMLInputElement).value }"
                />
                <label class="block text-xs text-[var(--ink-700)]">Шрифт</label>
                <select v-model="designDraft.body_font_family" class="w-full rounded-lg border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-1.5 text-xs">
                  <option :value="null">Как общий</option>
                  <option v-for="font in fontOptions" :key="font.value" :value="font.value">{{ font.label }}</option>
                </select>
              </div>
            </div>

            <div v-else-if="inspectorTab === 'layout'" class="space-y-3">
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Отступы: {{ designDraft.padding }} px</label>
              <input v-model.number="designDraft.padding" type="range" min="8" max="80" class="w-full" />
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Расположение</label>
              <select v-model="designDraft.layout" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-2 text-sm">
                <option value="text_top">Текст сверху</option>
                <option value="text_bottom">Текст снизу</option>
                <option value="center">Центр</option>
                <option value="sides">По сторонам</option>
              </select>
              <label class="block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Выравнивание</label>
              <select v-model="designDraft.alignment" class="w-full rounded-xl border border-[var(--stroke-soft)] bg-white p-2 text-sm">
                <option value="left">Слева</option>
                <option value="center">По центру</option>
                <option value="right">Справа</option>
              </select>
            </div>

            <div v-else class="space-y-3">
              <label class="flex items-center justify-between rounded-xl bg-white px-3 py-2 text-sm text-[var(--ink-700)]"><span>Затемнить фон</span><input v-model="designDraft.darken" type="checkbox" /></label>
              <label class="flex items-center justify-between rounded-xl bg-white px-3 py-2 text-sm text-[var(--ink-700)]"><span>Показывать шапку</span><input v-model="designDraft.show_header" type="checkbox" /></label>
              <input v-model="designDraft.header_text" class="w-full rounded-lg border border-[var(--stroke-soft)] px-2 py-1.5 text-sm" placeholder="Текст шапки" />
              <label class="flex items-center justify-between rounded-xl bg-white px-3 py-2 text-sm text-[var(--ink-700)]"><span>Показывать подвал</span><input v-model="designDraft.show_footer" type="checkbox" /></label>
              <input v-model="designDraft.footer_text" class="w-full rounded-lg border border-[var(--stroke-soft)] px-2 py-1.5 text-sm" placeholder="Текст подвала" />
            </div>

            <div class="mt-4 rounded-xl border border-[var(--stroke-soft)] bg-white p-3">
              <div class="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Экспорт опции</div>
              <select v-model="exportFormat" class="mb-2 w-full rounded-lg border border-[var(--stroke-soft)] px-2 py-1.5 text-sm">
                <option value="png">PNG</option>
                <option value="jpg">JPG</option>
                <option value="webp">WEBP</option>
              </select>
              <label class="mb-2 flex items-center justify-between text-xs"><span>Скачать ZIP</span><input v-model="exportAsZip" type="checkbox" /></label>
              <div class="max-h-[90px] overflow-auto rounded-lg bg-[var(--bg-muted)] p-2 text-xs">
                <label v-for="item in slides" :key="item.id" class="mb-1 flex items-center justify-between">
                  <span>#{{ item.order }}</span>
                  <input :checked="selectedExportSlideIds.includes(item.id)" type="checkbox" @change="onToggleExportSlide(item.id, $event)" />
                </label>
              </div>
            </div>
          </aside>
          </div>
        </div>

        <div v-else-if="step === 'export'" class="min-h-[680px]">
          <div class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-4">
            <h2 class="font-display text-2xl font-bold text-[var(--ink-900)]">Экспорт</h2>
            <button class="rounded-xl border border-[var(--stroke-soft)] bg-white px-4 py-2 text-sm font-semibold text-[var(--ink-700)]" @click="step = 'editor'">Назад к редактору</button>
          </div>
          <div class="mb-3 rounded-xl border border-[var(--stroke-soft)] bg-white px-4 py-3 text-sm">Статус: <span class="font-semibold" :class="statusBadgeClass(exportStatus || 'idle')">{{ exportStatus || 'idle' }}</span><span v-if="lastError" class="ml-2 text-[var(--danger-600)]">{{ lastError }}</span></div>
          <div class="mt-5 flex justify-center"><button class="rounded-xl bg-[var(--brand-600)] px-6 py-3 font-semibold text-white" @click="downloadAll">Скачать</button></div>
        </div>
      </section>
    </div>
  </main>
</template>
