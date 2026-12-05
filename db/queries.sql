-- 1. Виды тренировок и число их опубликованных занятий.
SELECT wt.title,
       count(t.id) AS published
FROM workout_types wt
LEFT JOIN trainings t ON t.workout_type_id = wt.id AND t.status = 'published'
GROUP BY wt.id, wt.title
ORDER BY published DESC, wt.title;

-- 2. Тренеры и виды тренировок, которые они ведут.
SELECT u.full_name,
       string_agg(DISTINCT wt.title, ', ' ORDER BY wt.title) AS workouts
FROM users u
JOIN trainings t ON t.trainer_id = u.id
JOIN workout_types wt ON wt.id = t.workout_type_id
WHERE u.role = 'trainer'
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

-- 3. Клиенты, у которых две и больше подтверждённые записи, и число этих записей.
SELECT u.full_name,
       count(*) AS count
FROM users u
JOIN bookings b ON b.user_id = u.id
WHERE b.status = 'confirmed'
GROUP BY u.id, u.full_name
HAVING count(*) >= 2
ORDER BY u.full_name;

-- 4. Загрузка залов в декабре 2026: сколько часов зал занят занятиями
SELECT h.name,
       round(coalesce(sum(extract(epoch FROM (t.ends_at - t.starts_at))), 0) / 3600.0, 2) AS hours
FROM halls h
LEFT JOIN trainings t ON t.hall_id = h.id
    AND t.status <> 'cancelled'
    AND t.starts_at >= timestamptz '2026-12-01 00:00+07'
    AND t.starts_at <  timestamptz '2027-01-01 00:00+07'
GROUP BY h.id, h.name
ORDER BY hours DESC, h.name;

-- 5. Занятия с тегом «вечер» по времени начала.
SELECT wt.title,
       t.starts_at
FROM trainings t
JOIN workout_types wt ON wt.id = t.workout_type_id
JOIN training_tags tt ON tt.training_id = t.id
JOIN tags g ON g.id = tt.tag_id
WHERE g.name = 'вечер'
ORDER BY t.starts_at;
