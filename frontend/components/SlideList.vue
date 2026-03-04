<script setup lang="ts">
defineProps<{
  slides: Array<{ id: number; order: number; title: string }>
  activeSlideId: number | null
}>()

const emit = defineEmits<{
  (e: 'select', id: number): void
}>()
</script>

<template>
  <div class="rounded-xl border border-[#3b3f4a] bg-[#24262d] p-3">
    <div class="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">Slides</div>
    <div class="space-y-2">
      <button
        v-for="slide in slides"
        :key="slide.id"
        class="w-full rounded-lg px-3 py-2 text-left text-sm transition"
        :class="activeSlideId === slide.id ? 'bg-[#e0ab00] text-black' : 'bg-[#1a1c22] text-slate-100 hover:bg-[#2f323d]'"
        @click="emit('select', slide.id)"
      >
        {{ slide.order }}. {{ slide.title || 'Untitled' }}
      </button>
    </div>
  </div>
</template>
