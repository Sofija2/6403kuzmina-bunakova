from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

# базовые справочники
class TheaterCreate(BaseModel):
    name: str
    address: str

class TheaterOut(BaseModel):
    id: int
    name: str
    address: str
    class Config:
        from_attributes = True

class HallCreate(BaseModel):
    theater_id: int
    name: str
    capacity: int = Field(..., gt=0)

class HallOut(BaseModel):
    id: int
    theater_id: int
    name: str
    capacity: int
    class Config:
        from_attributes = True

class SeatOut(BaseModel):
    id: int
    hall_id: int
    row_number: int
    seat_number: int
    class Config:
        from_attributes = True

class AdministratorCreate(BaseModel):
    fio: str
    role: str

class AdministratorOut(BaseModel):
    id: int
    fio: str
    role: str
    class Config:
        from_attributes = True

# зрители
class ViewerCreate(BaseModel):
    fio: str = Field(..., description="ФИО зрителя")
    email: EmailStr
    password: str = Field(..., min_length=4, description="Пароль пользователя")

class ViewerLogin(BaseModel):
    email: EmailStr
    password: str

class ViewerOut(BaseModel):
    id: int
    fio: str
    email: str
    class Config:
        from_attributes = True

# постановки
class PerformanceCreate(BaseModel):
    title: str
    genre: Optional[str] = None
    duration: int = Field(..., gt=0)
    admin_id: int

class PerformanceUpdate(BaseModel):
    title: Optional[str] = None
    genre: Optional[str] = None
    duration: Optional[int] = Field(None, gt=0)

class PerformanceOut(BaseModel):
    id: int
    title: str
    genre: Optional[str]
    duration: int
    admin_id: int
    class Config:
        from_attributes = True

# сеансы
class EventCreate(BaseModel):
    performance_id: int
    hall_id: int
    event_time: datetime
    admin_id: Optional[int] = None

class EventUpdate(BaseModel):
    event_time: Optional[datetime] = None
    hall_id: Optional[int] = None

class EventOut(BaseModel):
    id: int
    event_time: datetime
    performance_id: int
    hall_id: int
    admin_id: Optional[int]
    class Config:
        from_attributes = True

# заказы и билеты
class TicketOut(BaseModel):
    id: int
    seat_id: int
    price: Decimal
    status: str
    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    viewer_id: int
    event_id: int
    seat_ids: List[int] = Field(..., min_length=1)
    price_per_seat: Decimal = Field(..., gt=0)
    admin_id: Optional[int] = None

class OrderOut(BaseModel):
    id: int
    viewer_id: int
    status: str
    total_price: Decimal
    created_at: datetime
    tickets: List[TicketOut] = []
    class Config:
        from_attributes = True

class CancelTicketsRequest(BaseModel):
    ticket_ids: List[int] = Field(..., min_length=1)


class HallStatsOut(BaseModel):
    event_id: int
    total_seats: int
    free_seats: int
    busy_seats: int
    occupancy_percent: float
    free_seat_ids: list[int]