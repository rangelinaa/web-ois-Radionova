<script setup lang="ts">
import type { Training } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()

const user = useUser()
const { data: training, error, refresh } = await useFetch<Training>(() => `/api/trainings/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого занятия нет' : 'Не удалось загрузить занятие',
    fatal: true,
  })
}

const STATUS: Record<string, string> = {
  draft: 'Черновик',
  cancelled: 'Отменено',
  completed: 'Проведено',
}

// BR-8: список группы — тренеру этого занятия и администратору (API проверяет то же самое)
const canSeeGroup = computed(() =>
  !!user.value && !!training.value
  && (user.value.role === 'admin' || (user.value.role === 'trainer' && user.value.id === training.value.trainer_id)),
)
const live = useLiveTraining(() => training.value ?? { id: 0, free_seats: 0, status: 'draft' })
const canEdit = computed(() => user.value?.role === 'admin')
const refreshKey = ref(0)

async function changed() {
  await refresh()
  refreshKey.value++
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
      <dd><SeatsLabel :training="training" show-capacity /></dd>
    </dl>

    <p v-if="STATUS[live.status.value]" class="badge">{{ STATUS[live.status.value] }}</p>
    <p class="event__description">{{ training.workout_type.description }}</p>

    <NuxtLink v-if="canEdit" :to="`/trainings/${training.id}/edit`" class="button button--ghost">Изменить</NuxtLink>

    <ViewersCount :training-id="training.id" />

    <BookButton v-if="live.bookable.value" :training="training" @changed="changed" />

    <ParticipantsList v-if="canSeeGroup" :training-id="training.id" :refresh-key="refreshKey" />
  </article>
</template>
