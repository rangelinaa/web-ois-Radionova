<script setup lang="ts">
const user = useUser()

async function logout() {
  await $fetch('/bff/logout', { method: 'POST' }).catch(() => {})
  user.value = null
  await navigateTo('/')
}
</script>

<template>
  <header class="header">
    <div class="container header__inner">
      <NuxtLink to="/" class="header__logo">ЗАПИСЬ</NuxtLink>
      <span class="header__tagline">групповые тренировки</span>
      <LiveIndicator />
      <nav class="header__nav">
        <template v-if="user">
          <NuxtLink v-if="user.role === 'admin'" to="/trainings/new">Создать</NuxtLink>
          <NuxtLink to="/me">Мои записи</NuxtLink>
          <span class="header__user">{{ user.full_name }}</span>
          <button class="header__logout" @click="logout">Выйти</button>
        </template>
        <template v-else>
          <NuxtLink to="/login">Войти</NuxtLink>
          <NuxtLink to="/register">Регистрация</NuxtLink>
        </template>
      </nav>
    </div>
  </header>
</template>
