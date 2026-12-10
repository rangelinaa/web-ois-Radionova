export interface WorkoutType {
  id: number
  title: string
  slug: string
  description: string
  level: string
}

export interface Hall {
  id: number
  name: string
  capacity: number
}

export interface Training {
  id: number
  workout_type_id: number
  trainer_id: number
  hall_id: number
  starts_at: string
  ends_at: string
  capacity: number
  status: string
  workout_type: WorkoutType
  hall: Hall
  free_seats: number
}

export interface TrainingPage {
  items: Training[]
  total: number
  page: number
  size: number
}
