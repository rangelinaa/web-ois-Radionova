<script setup lang="ts">
import type { MyBooking, Training } from '~/types/api'

const props = defineProps<{ training: Training }>()
const emit = defineEmits<{ changed: [] }>()

const { free } = useLiveTraining(() => props.training)
const user = useUser()
const route = useRoute()

// статус записи зависит от человека, поэтому запрашивается в браузере, а не при сборке страницы на сервере
const { data: mine, status, refresh } = await useFetch<{ bookings: MyBooking[] }>('/bff/my', {
  server: false,
  immediate: !!user.value,
})
const booked = computed(() => mine.value?.bookings.some(b => b.training_id === props.training.id) ?? false)

const pending = ref(false)
const message = ref('')

async function act(method: 'POST' | 'DELETE') {
  message.value = ''
  pending.value = true
  try {
    await $fetch(`/bff/trainings/${props.training.id}/booking`, { method })
    await refresh()
    emit('changed')
  }
  catch (e) {
    message.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <div class="register">
    <NuxtLink v-if="!user" class="button" :to="{ path: '/login', query: { next: route.fullPath } }">
      Войти, чтобы записаться
    </NuxtLink>
    <button v-else-if="status !== 'success'" class="button" disabled>Проверяем запись…</button>
    <template v-else-if="booked">
      <p class="register__status">Вы записаны</p>
      <button class="button button--ghost" :disabled="pending" @click="act('DELETE')">Отменить запись</button>
    </template>
    <button v-else class="button" :disabled="pending || free <= 0" @click="act('POST')">
      {{ free > 0 ? 'Записаться' : 'Мест нет' }}
    </button>
    <p v-if="message" class="form__error" role="alert">{{ message }}</p>
  </div>
</template>
