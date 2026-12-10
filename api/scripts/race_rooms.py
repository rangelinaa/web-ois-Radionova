"""Гонка за зал: три запроса одновременно создают занятия в одном зале на одно время.

Запуск (внутри контейнера api, сервер уже работает):
    docker compose exec api python scripts/race_rooms.py

Занятия создаёт администратор (нужен вход). Тренеры у трёх занятий разные (2, 3, 4), чтобы конфликтовать мог только зал.
Созданные в ходе опыта занятия в конце удаляются.
"""
import random
import threading
from datetime import datetime, timedelta, timezone

import httpx

BASE = "http://localhost:8000"
TOMSK = timezone(timedelta(hours=7))
TRAINER_IDS = [2, 3, 4]  # Ирина Котова, Глеб Ферзев, Мария Орлова (порядок из seed.py)
HALL_ID = 4              # «Зона растяжки»: в демо-данных пустая
WORKOUT_TYPE_ID = 2      # «Йога»
ADMIN = {"email": "admin@zapis.local", "password": "zapis-demo-password"}


def main() -> None:
    # Случайное свободное время в 2027 году, чтобы повторные запуски не мешали друг другу
    start = datetime(2027, 1, 1, 8, tzinfo=TOMSK) + timedelta(days=random.randint(0, 300), hours=random.randint(0, 12))
    end = start + timedelta(hours=1)

    client = httpx.Client(base_url=BASE, timeout=10)
    client.post("/api/auth/login", json=ADMIN).raise_for_status()  # cookie сессии сохраняется в client

    barrier = threading.Barrier(len(TRAINER_IDS))
    responses: list[httpx.Response | None] = [None] * len(TRAINER_IDS)

    def worker(index: int) -> None:
        payload = {
            "workout_type_id": WORKOUT_TYPE_ID,
            "trainer_id": TRAINER_IDS[index],
            "hall_id": HALL_ID,
            "starts_at": start.isoformat(),
            "ends_at": end.isoformat(),
            "capacity": 8,
        }
        barrier.wait()  # все потоки отправляют запрос одновременно
        responses[index] = client.post("/api/trainings", json=payload)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(len(TRAINER_IDS))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    print(f"Зал {HALL_ID}, время {start:%d.%m.%Y %H:%M}–{end:%H:%M}")
    created = []
    for index, response in enumerate(responses, start=1):
        body = response.json()
        print(f"запрос {index}: {response.status_code}  {body.get('detail', body.get('id'))}")
        if response.status_code == 201:
            created.append(body["id"])
    print(f"создано занятий: {len(created)}")

    for training_id in created:  # убираем за собой
        client.delete(f"/api/trainings/{training_id}")


if __name__ == "__main__":
    main()
