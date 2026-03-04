<template>
  <aside class="w-full rounded-3xl border border-[var(--stroke-soft)] bg-[var(--bg-surface)] p-4 text-[var(--ink-700)] shadow-[0_20px_50px_rgba(57,80,255,0.08)] lg:w-[260px]">
    <div class="mb-6 flex items-center gap-3">
      <div class="grid h-10 w-10 place-content-center rounded-2xl bg-[var(--brand-600)] text-lg font-black text-white">T</div>
      <div>
        <div class="font-display text-2xl font-bold leading-none text-[var(--ink-900)]">trendsee</div>
        <div class="mt-1 inline-flex rounded-full bg-[var(--brand-100)] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-[var(--brand-600)]">
          MVP
        </div>
      </div>
    </div>

    <div class="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Поиск контента</div>
    <nav class="space-y-1 text-sm">
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Главная</button>
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Поиск по слову</button>
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Мониторинг конкурентов</button>
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Контент-радар</button>
    </nav>

    <div class="mb-2 mt-5 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Работа с соцсетями</div>
    <nav class="space-y-1 text-sm">
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Кросс-постинг</button>
      <button class="w-full rounded-xl bg-[var(--brand-100)] px-3 py-2 text-left font-semibold text-[var(--brand-600)]">Карусели</button>
    </nav>

    <div class="mb-2 mt-5 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-500)]">Инструменты</div>
    <nav class="space-y-1 text-sm">
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">ИИ-сценарий</button>
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Анализ видео</button>
      <button class="w-full rounded-xl px-3 py-2 text-left transition hover:bg-[var(--bg-muted)]">Экспорт пакетов</button>
    </nav>

    <div class="mt-5 rounded-2xl border border-[var(--stroke-soft)] bg-[var(--bg-muted)] p-4">
      <div class="mb-2 flex items-center justify-between text-xs text-[var(--ink-700)]">
        <span class="font-bold text-[var(--ink-900)]">Токены</span>
        <span>1 245 / 4 497</span>
      </div>
      <div class="h-2 rounded-full bg-white/70">
        <div class="h-2 w-1/2 rounded-full bg-[var(--brand-600)]"></div>
      </div>
      <div class="mt-3 text-xs text-[var(--ink-500)]">Осталось примерно 3 252 токена до обновления лимита.</div>
    </div>

    <div class="mt-5 rounded-2xl bg-[var(--ink-900)] px-3 py-3 text-xs text-white/75">
      <div class="font-semibold text-white">Jenny Appleseed</div>
      <div class="mt-0.5">Creator plan</div>
    </div>
  </aside>
</template>
