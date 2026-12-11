import type { MaybeRefOrGetter } from 'vue'
import type { Training } from '~/types/api'

export interface LiveSeats {
  free_seats: number
  status: string
}

export const useLiveSeats = () => useState<Record<number, LiveSeats>>('live-seats', () => ({}))

export const useLiveStatus = () => useState<StreamStatus>('live-status', () => 'connecting')

export function useLiveTraining(training: MaybeRefOrGetter<Pick<Training, 'id' | 'free_seats' | 'status'>>) {
  const live = useLiveSeats()
  const current = computed(() => {
    const { id, free_seats, status } = toValue(training)
    return live.value[id] ?? { free_seats, status }
  })
  const status = computed(() => current.value.status)
  const free = computed(() => (status.value === 'published' ? current.value.free_seats : 0))
  return { free, status, bookable: computed(() => status.value === 'published') }
}
