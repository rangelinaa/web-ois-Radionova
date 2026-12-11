<script setup lang="ts">
import type { Participant } from '~/types/api'

const props = defineProps<{ trainingId: number, refreshKey?: number }>()

// список только для тренера занятия и администратора: запрашивается в браузере, в HTML страницы его нет
const { data, status, error, refresh } = await useFetch<Participant[]>(
  () => `/bff/trainings/${props.trainingId}/participants`,
  { server: false },
)
watch(() => props.refreshKey, () => refresh())
</script>

<template>
  <section class="participants">
    <h2>Участники<template v-if="data"> ({{ data.length }})</template></h2>
    <p v-if="status === 'pending'" class="empty">Загружаем…</p>
    <p v-else-if="error" class="form__error" role="alert">{{ apiErrorMessage(error) }}</p>
    <p v-else-if="!data?.length" class="empty">Пока никто не записан</p>
    <ol v-else class="participants__list">
      <li v-for="(p, i) in data" :key="i">
        <span>{{ p.full_name }}</span>
        <span class="card__where">записан(а) {{ formatDate(p.created_at) }}, {{ formatTime(p.created_at) }}</span>
      </li>
    </ol>
  </section>
</template>
