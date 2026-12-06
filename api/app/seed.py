from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Booking, Hall, Training, User, WorkoutType, Tag

TOMSK = timezone(timedelta(hours=7))


def dec(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=TOMSK)


def main() -> None:
    with SessionLocal() as session:
        if session.scalar(select(User.id).limit(1)) is not None:
            print("В базе уже есть данные.")
            return

        admin = User(email="admin@zapis.local", full_name="Администратор Системы", password_hash="-", role="admin")
        irina = User(email="irina@zapis.local", full_name="Ирина Котова", password_hash="-", role="trainer")
        gleb = User(email="gleb@zapis.local", full_name="Глеб Ферзев", password_hash="-", role="trainer")
        maria = User(email="maria@zapis.local", full_name="Мария Орлова", password_hash="-", role="trainer")
        anna = User(email="anna@zapis.local", full_name="Анна Смирнова", password_hash="-")
        boris = User(email="boris@zapis.local", full_name="Борис Ковалёв", password_hash="-")
        vera = User(email="vera@zapis.local", full_name="Вера Лебедева", password_hash="-")
        denis = User(email="denis@zapis.local", full_name="Денис Орлов", password_hash="-")
        session.add_all([admin, irina, gleb, maria, anna, boris, vera, denis])

        back = WorkoutType(title="Здоровая спина", description="Укрепление мышц спины и исправление осанки", level="any")
        yoga = WorkoutType(title="Йога", description="Мягкая практика для гибкости и расслабления", level="beginner")
        pilates = WorkoutType(title="Пилатес", description="Упражнения для мышц кора и осанки", level="any")
        session.add_all([back, yoga, pilates])

        small = Hall(name="Малый зал", capacity=15)
        big = Hall(name="Большой зал", capacity=30)
        yoga_hall = Hall(name="Зал для йоги", capacity=12)
        stretch = Hall(name="Зона растяжки", capacity=10)
        session.add_all([small, big, yoga_hall, stretch])

        yoga_evening = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=dec(10, 19), ends_at=dec(10, 20, 15), capacity=12, status="published",
        )
        back_morning = Training(
            workout_type=back, trainer=gleb, hall=small,
            starts_at=dec(11, 9), ends_at=dec(11, 10), capacity=15, status="published",
        )
        yoga_small_group = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=dec(12, 19), ends_at=dec(12, 20), capacity=2, status="published",
        )
        pilates_basics = Training(
            workout_type=pilates, trainer=irina, hall=big,
            starts_at=dec(13, 18), ends_at=dec(13, 19, 45), capacity=30, status="draft",
        )
        back_extra = Training(
            workout_type=back, trainer=gleb, hall=small,
            starts_at=dec(11, 9, 30), ends_at=dec(11, 10, 30), capacity=15, status="cancelled",
        )
        yoga_past = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=dec(1, 19), ends_at=dec(1, 20, 15), capacity=12, status="completed",
        )
        session.add_all([yoga_evening, back_morning, yoga_small_group, pilates_basics, back_extra, yoga_past])

        session.add_all([
            Booking(training=yoga_evening, user=anna),
            Booking(training=yoga_evening, user=boris),
            Booking(training=yoga_evening, user=denis),
            Booking(training=back_morning, user=boris),
            Booking(training=yoga_small_group, user=anna),
            Booking(training=yoga_small_group, user=vera, status="cancelled"),
            Booking(training=yoga_past, user=anna, status="attended"),
            Booking(training=yoga_past, user=boris),
        ])

        tags = {name: Tag(name=name) for name in ("для начинающих", "утро", "вечер", "спина")}
        session.add_all(tags.values())
        yoga_evening.tags = [tags["для начинающих"], tags["вечер"]]
        back_morning.tags = [tags["утро"], tags["спина"]]
        yoga_small_group.tags = [tags["вечер"]]
        pilates_basics.tags = [tags["для начинающих"]]
        
        session.commit()
        print("Демо-данные загружены: 8 пользователей, 3 вида тренировок, 4 зала, 6 занятий, 8 записей")


if __name__ == "__main__":
    main()
