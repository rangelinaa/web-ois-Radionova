<script setup lang="ts">
import type { Training } from '~/types/api'

const props = defineProps<{ training: Training, showCapacity?: boolean }>()
const { free } = useLiveTraining(() => props.training)

const changed = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
watch(free, () => {
  changed.value = true
  clearTimeout(timer)
  timer = setTimeout(() => (changed.value = false), 1500)
})
</script>

<template>
  <span class="seats" :class="{ 'seats--none': free <= 0, 'seats--changed': changed }">
    {{ seatsLabel(free) }}<template v-if="showCapacity && free > 0"> из {{ training.capacity }}</template>
  </span>
</template>
