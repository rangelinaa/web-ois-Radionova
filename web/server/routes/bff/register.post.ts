export default defineEventHandler(async (event) => {
  const body = (await readBody(event)) ?? {}

  let created
  try {
    created = await callApi(event, '/api/auth/register', { method: 'POST', body })
  }
  catch {
    setResponseStatus(event, 503)
    return { detail: 'Сервер недоступен. Попробуйте ещё раз.', code: 'api_unavailable' }
  }
  if (created.status !== 201) {
    setResponseStatus(event, created.status)
    return created.data
  }

  let login = null
  try {
    login = await callApi(event, '/api/auth/login', { method: 'POST', body: { email: body.email, password: body.password } })
  }
  catch {
    login = null
  }
  if (login?.status === 200) return login.data

  setResponseStatus(event, 202)
  return { registered: true, logged_in: false }
})
