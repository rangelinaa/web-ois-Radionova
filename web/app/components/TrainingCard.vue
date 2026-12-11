<script setup lang="ts">
import type { Training } from '~/types/api'

defineProps<{ training: Training }>()
</script>

<template>
  <article class="card">
    <p class="card__club">
      <NuxtLink :to="`/workout-types/${training.workout_type.slug}`">О виде: {{ training.workout_type.title }}</NuxtLink>
    </p>
    <h2 class="card__title">
      <NuxtLink :to="`/trainings/${training.id}`">{{ training.workout_type.title }}</NuxtLink>
    </h2>
    <p class="card__when">
      {{ formatDate(training.starts_at) }} · {{ formatTimeRange(training.starts_at, training.ends_at) }}
    </p>
    <p class="card__where">{{ training.hall.name }}</p>
    <p class="card__seats"><SeatsLabel :training="training" /></p>
  </article>
</template>
