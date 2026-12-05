from fastapi import FastAPI

from app.routers import catalog, events, system

TAGS = [
    {"name": "Занятия", "description": "Расписание: создание, просмотр, изменение и удаление занятий."},
    {"name": "Справочники", "description": "Виды тренировок и залы."},
    {"name": "Служебное", "description": "Проверка, что сервис жив."},
]

app = FastAPI(
    title="ФитЗапись API",
    description="API записи на групповые тренировки в спортзале. Бизнес-правила BR-1…BR-10 — в tz.md.",
    version="0.2.0",
    openapi_tags=TAGS,
)

app.include_router(system.router)
app.include_router(catalog.router)
app.include_router(events.router)
