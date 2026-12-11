<script setup lang="ts">
import type { ViewersUpdate } from '~/types/api'

const props = defineProps<{ trainingId: number }>()
const viewers = ref<number | null>(null)
let stream: LiveStream | null = null

onMounted(() => {
  stream = openLiveStream(`/api/live/trainings/${props.trainingId}/viewers`, {
    viewers(data) {
      viewers.value = (JSON.parse(data) as ViewersUpdate).viewers
    },
  })
})
onBeforeUnmount(() => stream?.stop())
</script>

<template>
  <p v-if="viewers !== null" class="viewers">Сейчас смотрят: {{ viewers }}</p>
</template>
