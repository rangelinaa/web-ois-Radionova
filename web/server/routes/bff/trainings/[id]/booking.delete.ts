export default defineEventHandler((event) =>
  relayApi(event, `/api/trainings/${idParam(event)}/bookings/me`, { method: 'DELETE' }),
)
