from collections.abc import AsyncIterable

from fastapi import APIRouter
from fastapi.sse import EventSourceResponse, ServerSentEvent
from starlette.concurrency import run_in_threadpool

from app.db import SessionLocal
from app.live import hub, seats_snapshot, viewers

router = APIRouter(prefix="/api/live", tags=["Реальное время"])


def load_snapshot() -> list[dict]:
    with SessionLocal() as session:
        return seats_snapshot(session)


@router.get("/seats", response_class=EventSourceResponse, summary="Поток свободных мест и статусов занятий")
async def seats_stream() -> AsyncIterable[ServerSentEvent]:
    """Первым приходит `snapshot` со всеми будущими занятиями, затем `seats` при каждом изменении."""
    subscription = hub.subscribe()
    try:
        snapshot = await run_in_threadpool(load_snapshot)
        yield ServerSentEvent(event="snapshot", data=snapshot, retry=3000)
        while not (subscription.dropped and subscription.queue.empty()):
            payload = await subscription.queue.get()
            yield ServerSentEvent(event="seats", raw_data=payload)
    finally:
        hub.unsubscribe(subscription)


@router.get(
    "/trainings/{training_id}/viewers",
    response_class=EventSourceResponse,
    summary="Сколько человек сейчас смотрят занятие",
)
async def viewers_stream(training_id: int) -> AsyncIterable[ServerSentEvent]:
    """При подключении и отключении любого зрителя все зрители занятия получают событие `viewers` с новым числом."""
    subscription = viewers.join(training_id)
    try:
        while True:
            payload = await subscription.queue.get()
            yield ServerSentEvent(event="viewers", raw_data=payload, retry=3000)
    finally:
        viewers.leave(training_id, subscription)
