<script setup lang="ts">
import type { Training } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()

const { data: training, error } = await useFetch<Training>(() => `/api/trainings/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого занятия нет' : 'Не удалось загрузить занятие',
    fatal: true,
  })
}

const when = computed(() =>
  training.value
    ? `${formatDate(training.value.starts_at)}, ${formatTimeRange(training.value.starts_at, training.value.ends_at)}`
    : '',
)

const description = computed(() =>
  training.value ? `${when.value}, ${training.value.hall.name}. ${training.value.workout_type.description}` : '',
)

useSeoMeta({
  title: () => training.value?.workout_type.title,
  description,
  ogTitle: () => training.value?.workout_type.title,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogUrl: () => `${config.public.siteUrl}/trainings/${route.params.id}`,
  ogType: 'website',
  ogSiteName: 'Запись на тренировки',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <article v-if="training" class="event">
    <NuxtLink to="/" class="back">← Всё расписание</NuxtLink>
    <p class="card__club">
      <NuxtLink :to="`/workout-types/${training.workout_type.slug}`">{{ training.workout_type.title }}</NuxtLink>
    </p>
    <h1>{{ training.workout_type.title }}</h1>

    <dl class="facts">
      <dt>Когда</dt>
      <dd>{{ when }}</dd>
      <dt>Где</dt>
      <dd>{{ training.hall.name }}</dd>
      <dt>Места</dt>
      <dd class="seats" :class="{ 'seats--none': training.free_seats <= 0 }">
        {{ seatsLabel(training.free_seats) }} из {{ training.capacity }}
      </dd>
    </dl>

    <p class="event__description">{{ training.workout_type.description }}</p>
  </article>
</template>
