import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
  const live = useLiveSeats()
  const status = useLiveStatus()

  onNuxtReady(() => {
    openLiveStream(
      '/api/live/seats',
      {
        snapshot(data) {
          const items: SeatsUpdate[] = JSON.parse(data)
          live.value = Object.fromEntries(items.map(i => [i.training_id, { free_seats: i.free_seats, status: i.status }]))
        },
        seats(data) {
          const { training_id, free_seats, status }: SeatsUpdate = JSON.parse(data)
          live.value[training_id] = { free_seats, status }
        },
      },
      s => (status.value = s),
    )
  })
})
