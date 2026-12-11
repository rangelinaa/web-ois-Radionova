export default defineEventHandler(async (event) => {
  const body = await readBody(event)
  return relayApi(event, `/api/trainings/${idParam(event)}`, { method: 'PATCH', body })
})
