<script setup lang="ts">
import type { Training, TrainingFormOptions } from '~/types/api'
import type { TrainingFormValues } from '~/components/TrainingForm.vue'

definePageMeta({ middleware: 'admin' })
useSeoMeta({ title: 'Изменить занятие', robots: 'noindex' })

const route = useRoute()
const id = String(route.params.id)

// useFetch с относительным адресом при сборке на сервере пересылает cookie браузера
const { data: training, error: loadError } = await useFetch<Training>(`/api/trainings/${id}`)
if (loadError.value) {
  const notFound = loadError.value.status === 404 || loadError.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого занятия нет' : 'Не удалось загрузить занятие',
    fatal: true,
  })
}
const { data: options } = await useFetch<TrainingFormOptions>('/bff/training-form')

// дата и время — именно томские, а не часового пояса браузера
const start = tomskDateTime(training.value!.starts_at)
const end = tomskDateTime(training.value!.ends_at)
const initial: TrainingFormValues = {
  workout_type_id: training.value!.workout_type_id,
  trainer_id: training.value!.trainer_id,
  hall_id: training.value!.hall_id,
  date: start.date,
  start: start.time,
  end: end.time,
  capacity: training.value!.capacity,
}

const error = ref('')
const pending = ref(false)

async function save(v: TrainingFormValues & { starts_at: string, ends_at: string }) {
  error.value = ''
  pending.value = true
  try {
    // вид тренировки у занятия не меняется, его в запрос не кладём
    await $fetch(`/bff/trainings/${id}`, {
      method: 'PATCH',
      body: { trainer_id: v.trainer_id, hall_id: v.hall_id, starts_at: v.starts_at, ends_at: v.ends_at, capacity: v.capacity },
    })
    await clearNuxtData(`/api/trainings/${id}`)
    await navigateTo(`/trainings/${id}`)
  }
  catch (e) {
    error.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <TrainingForm
    :options="options" :initial="initial" title="Изменить занятие" submit-label="Сохранить" pending-label="Сохраняем…"
    lock-type :error="error" :pending="pending" @submit="save"
  />
</template>
