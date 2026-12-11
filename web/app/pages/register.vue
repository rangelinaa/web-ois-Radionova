<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()

const fullName = ref('')
const email = ref('')
const password = ref('')
const errors = reactive<Record<string, string>>({})
const pending = ref(false)

const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

async function submit() {
  for (const key of Object.keys(errors)) delete errors[key]
  pending.value = true
  try {
    // один запрос: BFF создаёт пользователя и сразу входит под ним
    const answer = await $fetch<User | { registered: true, logged_in: false }>('/bff/register', {
      method: 'POST',
      body: { full_name: fullName.value, email: email.value, password: password.value },
    })
    if ('logged_in' in answer) {
      await navigateTo({ path: '/login', query: { registered: '1', ...(route.query.next ? { next: String(route.query.next) } : {}) } })
      return
    }
    user.value = answer
    await navigateTo(next.value)
  }
  catch (e) {
    Object.assign(errors, registerFieldErrors(e))
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>

    <label class="field">
      <span>Имя</span>
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" maxlength="200" :aria-invalid="!!errors.full_name">
      <small v-if="errors.full_name" class="field__error" role="alert">{{ errors.full_name }}</small>
    </label>

    <label class="field">
      <span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="username" required :aria-invalid="!!errors.email">
      <small v-if="errors.email" class="field__error" role="alert">{{ errors.email }}</small>
    </label>

    <label class="field">
      <span>Пароль</span>
      <input
        v-model="password" type="password" autocomplete="new-password" required minlength="15" maxlength="128"
        :aria-invalid="!!errors.password"
      >
      <small v-if="errors.password" class="field__error" role="alert">{{ errors.password }}</small>
      <small v-else class="form__hint">Не короче 15 символов</small>
    </label>

    <p v-if="errors.form" class="form__error" role="alert">{{ errors.form }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Регистрируем…' : 'Зарегистрироваться' }}</button>
    <p class="form__hint">Уже есть аккаунт? <NuxtLink to="/login">Войти</NuxtLink></p>
  </form>
</template>
