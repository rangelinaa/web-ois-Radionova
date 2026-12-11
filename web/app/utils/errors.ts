export function apiErrorMessage(error: unknown): string {
  const detail = (error as { data?: { detail?: unknown } } | null)?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map(item => String((item as { msg?: string }).msg ?? '').replace(/^Value error, /, ''))
      .join('; ')
  }
  return 'Не удалось связаться с сервером. Попробуйте ещё раз.'
}

/** Ошибки полей регистрации: ключ — имя поля, значение — текст под полем. */
export function registerFieldErrors(error: unknown): Record<string, string> {
  const e = error as { status?: number, statusCode?: number, data?: { detail?: unknown } } | null
  const status = e?.status ?? e?.statusCode
  const detail = e?.data?.detail
  const result: Record<string, string> = {}
  if (status === 409) {
    result.email = 'Этот email уже зарегистрирован'
  }
  else if (status === 422 && Array.isArray(detail)) {
    for (const item of detail as { loc?: unknown[] }[]) {
      const field = String(item.loc?.at(-1) ?? '')
      if (field === 'password') result.password = 'Пароль — не короче 15 символов'
      else if (field === 'email') result.email = 'Проверьте адрес почты'
      else if (field === 'full_name') result.full_name = 'Имя — от 2 до 200 символов'
    }
  }
  if (!Object.keys(result).length) result.form = apiErrorMessage(error)
  return result
}
