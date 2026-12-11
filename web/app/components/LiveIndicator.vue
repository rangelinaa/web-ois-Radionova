<script setup lang="ts">
const status = useLiveStatus()
</script>

<template>
  <span class="live" :class="status === 'open' ? 'live--on' : 'live--off'" role="status">
    <ClientOnly>
      {{ status === 'open' ? '● на связи' : '○ переподключаемся…' }}
      <template #fallback>○ переподключаемся…</template>
    </ClientOnly>
  </span>
</template>
