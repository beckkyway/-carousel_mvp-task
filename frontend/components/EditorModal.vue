<script setup lang="ts">
defineProps<{ title: string; visible: boolean }>()
const emit = defineEmits<{ (e: 'close'): void; (e: 'apply'): void }>()
</script>

<template>
  <div v-if="visible" class="fixed inset-0 z-40 flex items-center justify-center bg-black/35 p-4">
    <div class="w-full max-w-[560px] overflow-hidden rounded-3xl bg-[#f6f7fb] shadow-2xl">
      <div class="border-b border-[#e4e8f1] py-3 text-center text-xl font-semibold text-[#2f3442]">{{ title }}</div>
      <div class="space-y-3 p-4">
        <slot />
      </div>
      <div class="border-t border-[#e4e8f1] px-4 py-3">
        <div class="mb-3 flex items-center gap-2 text-sm text-[#616b80]">
          <input type="checkbox" />
          <span>Применить ко всем слайдам</span>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <button class="rounded-xl bg-[#eaedf4] py-2 font-semibold text-[#30394c]" @click="emit('close')">Отмена</button>
          <button class="rounded-xl bg-[#303acb] py-2 font-semibold text-white" @click="emit('apply')">Применить</button>
        </div>
      </div>
    </div>
  </div>
</template>
