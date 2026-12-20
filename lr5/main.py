

from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import grpc

from db import SessionLocal
import crud
import schemas

import seating_pb2
import seating_pb2_grpc
from grpc_client import get_seat_advisor
from rabbitmq_publisher import send_event

app = FastAPI(title="Theater REST API", description="REST API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

auth_router = APIRouter(tags=["Auth & Viewers"])
catalogs_router = APIRouter(tags=["Catalogs"])
perf_router = APIRouter(prefix="/performances", tags=["Performances"])
event_router = APIRouter(prefix="/events", tags=["Events"])
order_router = APIRouter(prefix="/orders", tags=["Orders & Booking"])

# регистрация и авторизация
@auth_router.post("/register", response_model=schemas.ViewerOut, status_code=status.HTTP_201_CREATED)
def register(viewer: schemas.ViewerCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_viewer(db, fio=viewer.fio, email=viewer.email, password=viewer.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@auth_router.post("/login", response_model=schemas.ViewerOut)
def login(credentials: schemas.ViewerLogin, db: Session = Depends(get_db)):
    viewer = crud.get_viewer_by_email(db, email=credentials.email)
    if not viewer or viewer.password_hash != crud.get_password_hash(credentials.password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    return viewer

# каталоги (справочные запросы к БД)
@catalogs_router.post("/theaters", response_model=schemas.TheaterOut, status_code=status.HTTP_201_CREATED)
def create_theater(theater: schemas.TheaterCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_theater(db, name=theater.name, address=theater.address)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@catalogs_router.post("/halls", response_model=schemas.HallOut, status_code=status.HTTP_201_CREATED)
def create_hall(hall: schemas.HallCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_hall(db, theater_id=hall.theater_id, name=hall.name, capacity=hall.capacity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@catalogs_router.post("/administrators", response_model=schemas.AdministratorOut, status_code=status.HTTP_201_CREATED)
def create_admin(admin: schemas.AdministratorCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_administrator(db, fio=admin.fio, role=admin.role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@catalogs_router.get("/theaters", response_model=List[schemas.TheaterOut])
def get_theaters(db: Session = Depends(get_db)):
    return crud.get_theaters(db)

@catalogs_router.get("/halls", response_model=List[schemas.HallOut])
def get_halls(theater_id: Optional[int] = None, db: Session = Depends(get_db)):
    return crud.get_halls(db, theater_id=theater_id)

@catalogs_router.get("/administrators", response_model=List[schemas.AdministratorOut])
def get_admins(db: Session = Depends(get_db)):
    return crud.get_administrators(db)

@catalogs_router.get("/genres", response_model=List[str])
def get_genres(db: Session = Depends(get_db)):
    return crud.get_genres(db)

# постановки
@perf_router.get("/", response_model=List[schemas.PerformanceOut])
def list_performances(genre: Optional[str] = None, db: Session = Depends(get_db)):
    return crud.get_performances(db, genre=genre)

@perf_router.post("/", response_model=schemas.PerformanceOut, status_code=status.HTTP_201_CREATED)
def create_perf(perf: schemas.PerformanceCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_performance(db, title=perf.title, genre=perf.genre, duration=perf.duration, admin_id=perf.admin_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@perf_router.patch("/{perf_id}", response_model=schemas.PerformanceOut)
def update_perf(perf_id: int, perf: schemas.PerformanceUpdate, db: Session = Depends(get_db)):
    try:
        return crud.update_performance(db, performance_id=perf_id, title=perf.title, genre=perf.genre, duration=perf.duration)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@perf_router.delete("/{perf_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_perf(perf_id: int, db: Session = Depends(get_db)):
    try:
        crud.delete_performance(db, performance_id=perf_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# сеансы
@event_router.get("/", response_model=List[schemas.EventOut])
def list_events(perf_id: Optional[int] = None, theater_id: Optional[int] = None, genre: Optional[str] = None, upcoming_only: bool = True, db: Session = Depends(get_db)):
    return crud.get_events(db, performance_id=perf_id, theater_id=theater_id, genre=genre, upcoming_only=upcoming_only)

@event_router.post("/", response_model=schemas.EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(event: schemas.EventCreate, db: Session = Depends(get_db)):
    try:
        created = crud.create_event(db, performance_id=event.performance_id, hall_id=event.hall_id, event_time=event.event_time, admin_id=event.admin_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await send_event("event_created", {
        "event_id": created.id,
        "performance_id": created.performance_id,
        "hall_id": created.hall_id,
        "event_time": created.event_time.isoformat(),
    })
    return created

@event_router.patch("/{event_id}", response_model=schemas.EventOut)
async def update_event_details(event_id: int, event: schemas.EventUpdate, db: Session = Depends(get_db)):
    try:
        updated = crud.update_event(db, event_id=event_id, event_time=event.event_time, hall_id=event.hall_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await send_event("event_updated", {
        "event_id": updated.id,
        "performance_id": updated.performance_id,
        "hall_id": updated.hall_id,
        "event_time": updated.event_time.isoformat(),
    })
    return updated

@event_router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event_endpoint(event_id: int, db: Session = Depends(get_db)):
    try:
        crud.delete_event(db, event_id=event_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@event_router.get("/{event_id}/free-seats", response_model=List[schemas.SeatOut])
def get_event_free_seats(event_id: int, db: Session = Depends(get_db)):
    try:
        return crud.get_free_seats(db, event_id=event_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/events/{event_id}/stats", response_model=schemas.HallStatsOut)
def get_event_stats(
    event_id: int,
    stub: seating_pb2_grpc.SeatAdvisorStub = Depends(get_seat_advisor),
):
    request = seating_pb2.StatsRequest(event_id=event_id)

    try:
        response = stub.GetHallStats(request, timeout=5)
    except grpc.RpcError as exc:
        if exc.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(status_code=404, detail=exc.details())
        raise HTTPException(status_code=503, detail=f"gRPC сервис недоступен: {exc.details()}")

    return schemas.HallStatsOut(
        event_id=event_id,
        total_seats=response.total_seats,
        free_seats=response.free_seats,
        busy_seats=response.busy_seats,
        occupancy_percent=response.occupancy_percent,
        free_seat_ids=list(response.free_seat_ids),
    )
# бронирование и заказы
@order_router.post("/", response_model=schemas.OrderOut, status_code=status.HTTP_201_CREATED)
async def book_tickets_endpoint(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    try:
        created_order = crud.book_tickets(db, viewer_id=order.viewer_id, event_id=order.event_id, seat_ids=order.seat_ids, price_per_seat=order.price_per_seat, admin_id=order.admin_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await send_event("order_created", {
        "order_id": created_order.id,
        "viewer_id": created_order.viewer_id,
        "event_id": order.event_id,
        "seat_ids": order.seat_ids,
        "total_price": str(created_order.total_price),
    })
    return created_order

@order_router.get("/{viewer_id}", response_model=List[schemas.OrderOut])
def get_viewer_history(viewer_id: int, db: Session = Depends(get_db)):
    return crud.get_viewer_orders(db, viewer_id=viewer_id)

@order_router.delete("/{order_id}", response_model=schemas.OrderOut)
async def cancel_entire_order(order_id: int, db: Session = Depends(get_db)):
    try:
        cancelled_order = crud.cancel_order(db, order_id=order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await send_event("order_cancelled", {
        "order_id": cancelled_order.id,
        "viewer_id": cancelled_order.viewer_id,
    })
    return cancelled_order

@order_router.post("/{order_id}/cancel-tickets", response_model=schemas.OrderOut)
async def cancel_specific_tickets(order_id: int, req: schemas.CancelTicketsRequest, db: Session = Depends(get_db)):
    try:
        updated_order = crud.cancel_tickets(db, order_id=order_id, ticket_ids=req.ticket_ids)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await send_event("tickets_cancelled", {
        "order_id": updated_order.id,
        "viewer_id": updated_order.viewer_id,
        "cancelled_ticket_ids": req.ticket_ids,
    })
    return updated_order

app.include_router(auth_router)
app.include_router(catalogs_router)
app.include_router(perf_router)
app.include_router(event_router)
app.include_router(order_router)

