export default defineEventHandler(async (event) => {
  const [types, trainers, halls] = await Promise.all([
    callApi(event, '/api/workout-types'),
    callApi(event, '/api/trainers'),
    callApi(event, '/api/halls'),
  ])
  for (const answer of [trainers, types, halls]) {
    if (answer.status !== 200) {
      setResponseStatus(event, answer.status)
      return answer.data
    }
  }
  return { workout_types: types.data, trainers: trainers.data, halls: halls.data }
})
