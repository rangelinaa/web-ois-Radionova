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

export interface Trainer {
  id: number
  full_name: string
}

export interface User {
  id: number
  email: string
  full_name: string
  role: 'client' | 'trainer' | 'admin'
}

export interface MyBooking {
  booking_id: number
  training_id: number
  workout_type: string
  starts_at: string
  hall: string
}

export interface Participant {
  full_name: string
  status: string
  created_at: string
}

export interface TrainingFormOptions {
  workout_types: WorkoutType[]
  trainers: Trainer[]
  halls: Hall[]
}

export interface SeatsUpdate {
  training_id: number
  free_seats: number
  status: string
}

export interface ViewersUpdate {
  training_id: number
  viewers: number
}
