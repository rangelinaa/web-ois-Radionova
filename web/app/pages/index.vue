<script setup lang="ts">
import type { TrainingPage, WorkoutType } from '~/types/api'

const PAGE_SIZE = 6

const route = useRoute()
const config = useRuntimeConfig()

const typeId = computed(() => Number(route.query.type) || undefined)
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const week = computed(() => route.query.days === '7')

// «Сегодня» по Томску: одинаково на сервере и в браузере, поэтому гидратация не расходится
const dateFrom = computed(() => (week.value ? tomskDate() : undefined))
const dateTo = computed(() => (week.value ? addDays(tomskDate(), 7) : undefined))

const { data: types } = await useFetch<WorkoutType[]>('/api/workout-types')

const { data: schedule, error } = await useFetch<TrainingPage>('/api/trainings', {
  query: { workout_type_id: typeId, date_from: dateFrom, date_to: dateTo, page, size: PAGE_SIZE },
})

if (error.value) {
  throw createError({ status: 502, statusText: 'Bad Gateway', message: 'Не удалось загрузить расписание', fatal: true })
}

const pages = computed(() => Math.ceil((schedule.value?.total ?? 0) / PAGE_SIZE))

function scheduleLink(type?: number, days = week.value, toPage = 1) {
  const query: Record<string, string> = {}
  if (type) query.type = String(type)
  if (days) query.days = '7'
  if (toPage > 1) query.page = String(toPage)
  return { path: '/', query }
}

const description = 'Расписание групповых тренировок: йога, пилатес, здоровая спина. Записаться можно онлайн.'
useSeoMeta({
  title: 'Расписание',
  description,
  ogTitle: 'Расписание групповых тренировок',
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: config.public.siteUrl,
  ogType: 'website',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <div>
    <h1>Расписание</h1>

    <nav class="filters filters--days" aria-label="Даты">
      <NuxtLink :to="scheduleLink(typeId, false)" class="chip" :class="{ 'chip--active': !week }">Все даты</NuxtLink>
      <NuxtLink :to="scheduleLink(typeId, true)" class="chip" :class="{ 'chip--active': week }">
        Ближайшие 7 дней
      </NuxtLink>
    </nav>

    <nav class="filters" aria-label="Виды тренировок">
      <NuxtLink :to="scheduleLink()" class="chip" :class="{ 'chip--active': !typeId }">Все</NuxtLink>
      <NuxtLink
        v-for="type in types"
        :key="type.id"
        :to="scheduleLink(type.id)"
        class="chip"
        :class="{ 'chip--active': type.id === typeId }"
      >
        {{ type.title }}
      </NuxtLink>
    </nav>

    <p v-if="!schedule?.items.length" class="empty">Здесь пока пусто — загляните позже.</p>

    <div v-else class="grid">
      <TrainingCard v-for="training in schedule.items" :key="training.id" :training="training" />
    </div>

    <nav v-if="pages > 1" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="scheduleLink(typeId, week, page - 1)">← Раньше</NuxtLink>
      <span>Страница {{ page }} из {{ pages }}</span>
      <NuxtLink v-if="page < pages" :to="scheduleLink(typeId, week, page + 1)">Позже →</NuxtLink>
    </nav>
  </div>
</template>
