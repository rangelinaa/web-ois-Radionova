<script setup lang="ts">
import type { MyBooking, User } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Мои записи', robots: 'noindex' })

const user = useUser()
const { data, error, refresh } = await useFetch<{ user: User, bookings: MyBooking[] }>('/bff/my')

if (error.value?.status === 401) {
  user.value = null
  await navigateTo({ path: '/login', query: { next: '/me' } })
}

const cancelling = ref<number | null>(null)
const message = ref('')

async function cancel(trainingId: number) {
  message.value = ''
  cancelling.value = trainingId
  try {
    await $fetch(`/bff/trainings/${trainingId}/booking`, { method: 'DELETE' })
    await refresh()
  }
  catch (e) {
    message.value = apiErrorMessage(e)
  }
  finally {
    cancelling.value = null
  }
}
</script>

<template>
  <div>
    <h1>Мои записи</h1>
    <p v-if="message" class="form__error" role="alert">{{ message }}</p>

    <p v-if="!data?.bookings.length" class="empty">
      Вы пока никуда не записаны. <NuxtLink to="/">Открыть расписание</NuxtLink>
    </p>

    <ul v-else class="my-list">
      <li v-for="item in data.bookings" :key="item.booking_id" class="my-item">
        <div>
          <NuxtLink :to="`/trainings/${item.training_id}`" class="my-item__title">{{ item.workout_type }}</NuxtLink>
          <p class="card__where">
            {{ formatDate(item.starts_at) }} · {{ formatTime(item.starts_at) }} · {{ item.hall }}
          </p>
        </div>
        <button class="button button--ghost" :disabled="cancelling === item.training_id" @click="cancel(item.training_id)">
          Отменить
        </button>
      </li>
    </ul>
  </div>
</template>
