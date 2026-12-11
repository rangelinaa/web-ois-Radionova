export default defineNuxtRouteMiddleware((to) => {
  const user = useUser().value
  if (!user) {
    return navigateTo({ path: '/login', query: { next: to.fullPath } })
  }
  if (user.role !== 'admin') {
    return abortNavigation(
      createError({
        status: 403,
        statusText: 'Forbidden',
        message: 'Создавать и менять занятия может только администратор',
        fatal: true,
      }),
    )
  }
})
