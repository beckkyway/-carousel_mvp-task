<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  carouselTitle?: string
  slide: { title: string; body: string; footer?: string } | null
  design: Record<string, any>
}>()

const tone = computed(() => props.design?.tone || 'light')
const layout = computed(() => props.design?.layout || 'text_top')

const bgColor = computed(() => {
  if (props.design?.background_type === 'color' && props.design?.background_color) return props.design.background_color
  if (tone.value === 'dark') return '#000000'
  if (tone.value === 'halftone') return '#d9d9d9'
  if (tone.value === 'color') return '#7dd3c7'
  return '#efefef'
})

const textColor = computed(() => (tone.value === 'dark' ? '#f3f4f6' : '#25272b'))
const accentColor = '#e0ab00'

const bodyStyle = computed(() => {
  if (layout.value === 'sides') return 'max-width: 48%; margin-left: auto;'
  return ''
})

const contentJustify = computed(() => {
  if (layout.value === 'text_bottom') return 'space-between'
  if (layout.value === 'center') return 'center'
  if (layout.value === 'sides') return 'center'
  return 'flex-start'
})
</script>

<template>
  <div class="figma-stage rounded-2xl p-8">
    <div class="toolbar-pill">
      <span class="dot">◌</span>
      <span class="dot">↩</span>
      <span class="dot">↕</span>
    </div>

    <div class="slide-card" :style="{ background: bgColor, color: textColor }">
      <div class="slide-topbar">
        <span class="back" :style="{ color: accentColor }">‹ Назад</span>
        <span class="center-actions" :style="{ color: tone === 'dark' ? '#6b7280' : '#b6b9be' }">↺ ↻ ⦿</span>
        <span class="done" :style="{ color: accentColor }">Готово</span>
      </div>

      <div class="slide-content" :style="{ justifyContent: contentJustify }">
        <div>
          <h3 class="slide-title">{{ slide?.title || 'Цель: поиск рабочей связки' }}</h3>
          <p class="slide-body" :style="bodyStyle">{{ slide?.body || 'Главная задача, которая стоит перед нами — найти наиболее эффективные каналы для привлечения трафика.' }}</p>
        </div>
        <p v-if="slide?.footer" class="slide-footer">{{ slide.footer }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.figma-stage {
  background: #1e1f24;
  min-height: 560px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 22px;
}
.toolbar-pill {
  background: #f7f7f7;
  color: #17181b;
  border-radius: 999px;
  display: flex;
  gap: 24px;
  padding: 10px 22px;
  font-size: 20px;
}
.slide-card {
  width: 290px;
  height: 363px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
}
.slide-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 15px;
  margin-bottom: 18px;
}
.center-actions {
  letter-spacing: 3px;
}
.slide-content {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.slide-title {
  font-size: 28px;
  line-height: 1.05;
  font-weight: 700;
  margin: 0 0 10px;
}
.slide-body {
  font-size: 19px;
  line-height: 1.18;
  margin: 0;
  white-space: pre-wrap;
}
.slide-footer {
  margin-top: auto;
  font-size: 14px;
  opacity: 0.85;
}
</style>
