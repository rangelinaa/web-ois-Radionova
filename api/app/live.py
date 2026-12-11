import asyncio
import json
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import func, make_url, select
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import Booking, Training

CHANNEL = "seats"
logger = logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)

FREE_SEATS = Training.capacity - (
    select(func.count(Booking.id))
    .where(Booking.training_id == Training.id, Booking.status != "cancelled")
    .correlate(Training)
    .scalar_subquery()
)


def notify_seats(session: Session, training_id: int) -> None:
    row = session.execute(
        select(Training.status, FREE_SEATS).where(Training.id == training_id)
    ).first()
    if row is None or row.status == "draft":
        return
    payload = json.dumps({"training_id": training_id, "free_seats": row[1], "status": row.status})
    session.execute(select(func.pg_notify(CHANNEL, payload)))


def seats_snapshot(session: Session) -> list[dict]:
    """Текущее состояние будущих занятий: опубликованных и отменённых (чтобы открытые страницы узнали об отмене)."""
    rows = session.execute(
        select(Training.id, FREE_SEATS, Training.status).where(
            Training.status.in_(("published", "cancelled")), Training.starts_at > func.now()
        )
    ).all()
    return [{"training_id": tid, "free_seats": free, "status": status} for tid, free, status in rows]


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:
    """Рассылка сообщений из LISTEN всем подключённым потокам этого процесса."""

    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        """Одно соединение LISTEN на весь процесс."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notify in conn.notifies():
                        self.publish(notify.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                await asyncio.sleep(2)


class ViewersHub:
    def __init__(self) -> None:
        self._rooms: dict[int, set[Subscription]] = {}

    def count(self, training_id: int) -> int:
        return len(self._rooms.get(training_id, ()))

    def join(self, training_id: int) -> Subscription:
        subscription = Subscription()
        self._rooms.setdefault(training_id, set()).add(subscription)
        self._broadcast(training_id)
        return subscription

    def leave(self, training_id: int, subscription: Subscription) -> None:
        room = self._rooms.get(training_id)
        if room is None:
            return
        room.discard(subscription)
        if not room:
            del self._rooms[training_id]
        else:
            self._broadcast(training_id)

    def _broadcast(self, training_id: int) -> None:
        payload = json.dumps({"training_id": training_id, "viewers": self.count(training_id)})
        for subscription in self._rooms.get(training_id, ()):
            if subscription.queue.full():
                subscription.queue.get_nowait()
            subscription.queue.put_nowait(payload)


hub = SeatsHub()
viewers = ViewersHub()
