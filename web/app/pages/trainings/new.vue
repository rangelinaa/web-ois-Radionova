<script setup lang="ts">
import type { Training, TrainingFormOptions } from '~/types/api'
import type { TrainingFormValues } from '~/components/TrainingForm.vue'

definePageMeta({ middleware: 'admin' })
useSeoMeta({ title: 'Новое занятие', robots: 'noindex' })

const { data: options } = await useFetch<TrainingFormOptions>('/bff/training-form')

const initial: TrainingFormValues = {
  workout_type_id: null, trainer_id: null, hall_id: null, date: '', start: '19:00', end: '20:00', capacity: 10,
}
const error = ref('')
const pending = ref(false)

async function save(v: TrainingFormValues & { starts_at: string, ends_at: string }) {
  error.value = ''
  pending.value = true
  try {
    const created = await $fetch<Training>('/bff/trainings', {
      method: 'POST',
      body: {
        workout_type_id: v.workout_type_id, trainer_id: v.trainer_id, hall_id: v.hall_id,
        starts_at: v.starts_at, ends_at: v.ends_at, capacity: v.capacity,
      },
    })
    await navigateTo(`/trainings/${created.id}`)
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
    :options="options" :initial="initial" title="Новое занятие" submit-label="Создать" pending-label="Создаём…"
    :error="error" :pending="pending" @submit="save"
  />
</template>
