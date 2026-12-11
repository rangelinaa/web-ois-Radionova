<script setup lang="ts">
import type { TrainingFormOptions } from '~/types/api'

export interface TrainingFormValues {
  workout_type_id: number | null
  trainer_id: number | null
  hall_id: number | null
  date: string
  start: string
  end: string
  capacity: number
}

const props = defineProps<{
  options: TrainingFormOptions | null | undefined
  initial: TrainingFormValues
  title: string
  submitLabel: string
  pendingLabel: string
  lockType?: boolean
  error?: string
  pending?: boolean
}>()
const emit = defineEmits<{ submit: [payload: TrainingFormValues & { starts_at: string, ends_at: string }] }>()

const form = reactive<TrainingFormValues>({ ...props.initial })
const hall = computed(() => props.options?.halls.find(h => h.id === form.hall_id))

// время в форме — по Томску
const tomsk = (date: string, time: string) => `${date}T${time}:00+07:00`

function submit() {
  emit('submit', { ...form, starts_at: tomsk(form.date, form.start), ends_at: tomsk(form.date, form.end) })
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <h1>{{ title }}</h1>

    <div class="form__row">
      <label class="field">
        <span>Вид тренировки</span>
        <select v-model.number="form.workout_type_id" required :disabled="lockType">
          <option :value="null" disabled>Выберите вид</option>
          <option v-for="t in options?.workout_types" :key="t.id" :value="t.id">{{ t.title }}</option>
        </select>
      </label>
      <label class="field">
        <span>Тренер</span>
        <select v-model.number="form.trainer_id" required>
          <option :value="null" disabled>Выберите тренера</option>
          <option v-for="t in options?.trainers" :key="t.id" :value="t.id">{{ t.full_name }}</option>
        </select>
      </label>
    </div>

    <label class="field">
      <span>Зал</span>
      <select v-model.number="form.hall_id" required>
        <option :value="null" disabled>Выберите зал</option>
        <option v-for="h in options?.halls" :key="h.id" :value="h.id">{{ h.name }} — до {{ h.capacity }} мест</option>
      </select>
    </label>

    <div class="form__row">
      <label class="field">
        <span>Дата</span>
        <input v-model="form.date" type="date" required>
      </label>
      <label class="field">
        <span>Начало</span>
        <input v-model="form.start" type="time" required>
      </label>
      <label class="field">
        <span>Конец</span>
        <input v-model="form.end" type="time" required>
      </label>
      <label class="field">
        <span>Мест</span>
        <input v-model.number="form.capacity" type="number" required min="1" :max="hall?.capacity ?? 200">
      </label>
    </div>

    <p class="form__hint">Время — по Томску.</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? pendingLabel : submitLabel }}</button>
  </form>
</template>
