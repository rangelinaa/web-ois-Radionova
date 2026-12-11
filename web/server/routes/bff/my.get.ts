export default defineEventHandler(async (event) => {
  const [me, bookings] = await Promise.all([
    callApi(event, '/api/auth/me'),
    callApi(event, '/api/me/bookings'),
  ])
  for (const answer of [me, bookings]) {
    if (answer.status !== 200) {
      setResponseStatus(event, answer.status)
      return answer.data
    }
  }
  return { user: me.data, bookings: bookings.data }
})
