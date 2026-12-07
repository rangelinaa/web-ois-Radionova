from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.admin import setup_admin
from app.errors import ApiError
from app.routers import auth, bookings, catalog, system, trainings

TAGS = [
    {"name": "Занятия", "description": "Расписание: просмотр, создание, изменение и удаление занятий."},
    {"name": "Записи", "description": "Запись на занятие, отмена, мои записи, участники."},
    {"name": "Вход", "description": "Регистрация, вход, выход, смена пароля."},
    {"name": "Справочники", "description": "Виды тренировок и залы."},
    {"name": "Служебное", "description": "Проверка, что сервис жив."},
]

app = FastAPI(
    title="Запись на групповые тренировки в спортзале",
    description="API записи на групповые тренировки в спортзале.",
    version="0.5.0",
    openapi_tags=TAGS,
)


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    """Ошибки бизнес-правил отвечают в формате ТЗ: {"detail": "...", "code": "..."}."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "code": exc.code})


app.include_router(system.router)
app.include_router(catalog.router)
app.include_router(trainings.router)
app.include_router(auth.router)
app.include_router(bookings.router)
app.include_router(bookings.me_router)

setup_admin(app)
