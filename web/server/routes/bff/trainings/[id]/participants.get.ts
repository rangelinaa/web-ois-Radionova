type Participant = { full_name: string, status: string, created_at: string, email?: string }

export default defineEventHandler(async (event) => {
  const { status, data } = await callApi<Participant[]>(event, `/api/trainings/${idParam(event)}/bookings`)
  if (status !== 200) {
    setResponseStatus(event, status)
    return data
  }
  // белый список полей: email и всё, что API добавит позже, до браузера не доходит
  return data.map(({ full_name, status, created_at }) => ({ full_name, status, created_at }))
})
