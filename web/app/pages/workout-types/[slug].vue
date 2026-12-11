<script setup lang="ts">
import type { TrainingPage, WorkoutType } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()

const { data: type, error } = await useFetch<WorkoutType>(() => `/api/workout-types/slug/${route.params.slug}`)

if (error.value) {
  const notFound = error.value.status === 404
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого вида тренировок нет' : 'Не удалось загрузить вид тренировки',
    fatal: true,
  })
}

const { data: schedule } = await useFetch<TrainingPage>('/api/trainings', {
  query: { workout_type_id: type.value?.id, size: 100 },
})

useSeoMeta({
  title: () => type.value?.title,
  description: () => type.value?.description,
  ogTitle: () => type.value?.title,
  ogDescription: () => type.value?.description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: () => `${config.public.siteUrl}/workout-types/${route.params.slug}`,
  ogType: 'website',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <div v-if="type">
    <NuxtLink to="/" class="back">← Всё расписание</NuxtLink>
    <h1>{{ type.title }}</h1>
    <p class="club__description">{{ type.description }}</p>

    <p v-if="!schedule?.items.length" class="empty">Для этого вида пока нет занятий</p>
    <div v-else class="grid">
      <TrainingCard v-for="training in schedule.items" :key="training.id" :training="training" />
    </div>
  </div>
</template>
