export default defineEventHandler(async (event) => {
  const body = (await readBody(event)) ?? {}

  // 1. регистрация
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

  // 2. сразу вход тем же паролем; cookie сессии callApi кладёт в ответ браузеру
  let login = null
  try {
    login = await callApi(event, '/api/auth/login', { method: 'POST', body: { email: body.email, password: body.password } })
  }
  catch {
    login = null
  }
  if (login?.status === 200) return login.data

  // аккаунт создан, а войти не вышло: браузер отправит человека на страницу входа
  setResponseStatus(event, 202)
  return { registered: true, logged_in: false }
})
