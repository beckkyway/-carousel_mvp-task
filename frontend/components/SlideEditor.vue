<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  slide: { id: number; title: string; body: string; footer: string } | null
}>()

const emit = defineEmits<{
  (e: 'save', payload: { id: number; title: string; body: string; footer: string }): void
}>()

const title = ref('')
const body = ref('')
const footer = ref('')

watch(
  () => props.slide,
  (slide) => {
    title.value = slide?.title || ''
    body.value = slide?.body || ''
    footer.value = slide?.footer || ''
  },
  { immediate: true }
)

const onSave = () => {
  if (!props.slide) return
  emit('save', { id: props.slide.id, title: title.value, body: body.value, footer: footer.value })
}
</script>

<template>
  <div class="rounded-xl border border-[#3b3f4a] bg-[#24262d] p-4">
    <div class="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-400">Slide Editor</div>
    <div v-if="slide" class="space-y-3">
      <input v-model="title" class="w-full rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2" placeholder="Title" />
      <textarea
        v-model="body"
        rows="8"
        class="w-full rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2"
        placeholder="Body"
      />
      <input v-model="footer" class="w-full rounded-lg border border-[#3b3f4a] bg-[#1a1c22] px-3 py-2" placeholder="Footer" />
      <button class="rounded-lg bg-[#e0ab00] px-4 py-2 text-sm font-semibold text-black" @click="onSave">Save slide</button>
    </div>
    <div v-else class="text-sm text-slate-400">No slide selected</div>
  </div>
</template>
