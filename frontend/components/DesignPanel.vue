<script setup lang="ts">
import { reactive, watch } from 'vue'

const props = defineProps<{
  design: Record<string, any>
}>()

const emit = defineEmits<{
  (e: 'save', payload: Record<string, any>): void
  (e: 'upload', file: File): void
}>()

const form = reactive({
  template: 'Classic',
  layout: 'text_top',
  tone: 'light',
  background_type: 'color',
  background_color: '#ffffff',
  darken: false,
  padding: 64,
  alignment: 'left',
  show_header: true,
  show_footer: true,
  apply_to_all: true
})

watch(
  () => props.design,
  (d) => {
    Object.assign(form, {
      template: d?.template ?? 'Classic',
      layout: d?.layout ?? 'text_top',
      tone: d?.tone ?? 'light',
      background_type: d?.background_type ?? 'color',
      background_color: d?.background_color ?? '#ffffff',
      darken: d?.darken ?? false,
      padding: d?.padding ?? 64,
      alignment: d?.alignment ?? 'left',
      show_header: d?.show_header ?? true,
      show_footer: d?.show_footer ?? true,
      apply_to_all: true
    })
  },
  { immediate: true }
)

const onSave = () => {
  emit('save', { ...form })
}

const onUpload = (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (file) emit('upload', file)
}
</script>

<template>
  <div class="rounded-xl border border-[#3b3f4a] bg-[#24262d] p-4">
    <div class="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-400">Design</div>
    <div class="grid gap-3">
      <select v-model="form.template" class="rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2">
        <option>Classic</option>
        <option>Bold</option>
        <option>Minimal</option>
      </select>

      <select v-model="form.layout" class="rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2">
        <option value="text_top">Text Top</option>
        <option value="text_bottom">Text Bottom</option>
        <option value="center">Center</option>
        <option value="sides">Sides</option>
      </select>

      <select v-model="form.tone" class="rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2">
        <option value="light">Light</option>
        <option value="color">Color</option>
        <option value="halftone">Halftone</option>
        <option value="dark">Dark</option>
      </select>

      <div class="flex gap-2">
        <button
          class="rounded-lg px-3 py-2 text-sm"
          :class="form.background_type === 'color' ? 'bg-[#e0ab00] text-black' : 'bg-[#1a1c22]'"
          @click="form.background_type = 'color'"
        >
          Color
        </button>
        <button
          class="rounded-lg px-3 py-2 text-sm"
          :class="form.background_type === 'asset' ? 'bg-[#e0ab00] text-black' : 'bg-[#1a1c22]'"
          @click="form.background_type = 'asset'"
        >
          Upload
        </button>
      </div>

      <input v-if="form.background_type === 'color'" v-model="form.background_color" type="color" class="h-10 w-full" />
      <input v-else type="file" accept="image/*" @change="onUpload" />

      <label class="text-sm">Padding: {{ form.padding }}</label>
      <input v-model.number="form.padding" type="range" min="0" max="200" />

      <select v-model="form.alignment" class="rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2">
        <option value="left">Left</option>
        <option value="center">Center</option>
        <option value="right">Right</option>
      </select>

      <label class="flex items-center gap-2 text-sm">
        <input v-model="form.darken" type="checkbox" />
        Darken background
      </label>
      <label class="flex items-center gap-2 text-sm">
        <input v-model="form.show_header" type="checkbox" />
        Show header
      </label>
      <label class="flex items-center gap-2 text-sm">
        <input v-model="form.show_footer" type="checkbox" />
        Show footer
      </label>
      <label class="flex items-center gap-2 text-sm">
        <input v-model="form.apply_to_all" type="checkbox" />
        Apply to all
      </label>

      <button class="rounded-lg bg-[#e0ab00] px-4 py-2 text-sm font-semibold text-black" @click="onSave">Save design</button>
    </div>
  </div>
</template>
