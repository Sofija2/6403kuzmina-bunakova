from __future__ import annotations

from decimal import Decimal

from typing import Optional
from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, contains_eager

from models import (
    Theater, Hall, Seat, Performance, Event,
    Viewer, Administrator, Order, Ticket,
)

import hashlib


def get_password_hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _save(session: Session, obj, conflict_message: str):
    session.add(obj)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ValueError(conflict_message)
    session.refresh(obj)
    return obj


def create_theater(session: Session, name: str, address: str) -> Theater:
    theater = Theater(name=name, address=address)
    return _save(session, theater, "Не удалось создать театр")


def create_hall(session: Session, theater_id: int, name: str, capacity: int) -> Hall:
    if capacity <= 0:
        raise ValueError("Вместимость зала должна быть положительной")
    hall = Hall(theater_id=theater_id, name=name, capacity=capacity)
    return _save(session, hall, "Не удалось создать зал: театр с таким id не найден")


def create_viewer(session: Session, fio: str, email: str, password: str) -> Viewer:
    fio = fio.strip()
    email = email.strip().lower()
    if not fio:
        raise ValueError("ФИО не может быть пустым")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Некорректный email")

    hashed_pwd = get_password_hash(password)
    viewer = Viewer(fio=fio, email=email, password_hash=hashed_pwd)
    return _save(session, viewer, "Зритель с таким email уже зарегистрирован")


def create_administrator(session: Session, fio: str, role: str) -> Administrator:
    admin = Administrator(fio=fio, role=role)
    return _save(session, admin, "Не удалось создать администратора")


def create_performance(session: Session, title: str, genre: str, duration: int, admin_id: int) -> Performance:
    if duration <= 0:
        raise ValueError("Продолжительность должна быть положительной")
    performance = Performance(title=title, genre=genre, duration=duration, admin_id=admin_id)
    return _save(session, performance, "Не удалось создать постановку: администратор не найден")


def create_event(session: Session, performance_id: int, hall_id: int, event_time: datetime,
                 admin_id: Optional[int] = None) -> Event:
    event = Event(performance_id=performance_id, hall_id=hall_id, event_time=event_time, admin_id=admin_id)
    return _save(session, event, "Не удалось создать сеанс: проверьте, что постановка, зал и администратор существуют")


def update_event_time(session: Session, event_id: int, new_time: datetime) -> Event:
    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")
    event.event_time = new_time
    session.commit()
    session.refresh(event)
    return event


def book_tickets(
        session: Session,
        viewer_id: int,
        event_id: int,
        seat_ids: list[int],
        price_per_seat: Decimal,
        admin_id: Optional[int] = None, ) -> Order:
    if not seat_ids:
        raise ValueError("Нужно выбрать хотя бы одно место")
    if len(set(seat_ids)) != len(seat_ids):
        raise ValueError("Одно и то же место указано несколько раз")
    if price_per_seat <= 0:
        raise ValueError("Цена места должна быть положительной")

    if session.get(Viewer, viewer_id) is None:
        raise ValueError("Зритель не найден")
    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")
    if admin_id is not None and session.get(Administrator, admin_id) is None:
        raise ValueError("Администратор не найден")

    seats = session.scalars(select(Seat).where(Seat.id.in_(seat_ids))).all()
    if len(seats) != len(seat_ids):
        raise ValueError("Некоторые из выбранных мест не найдены")
    if any(seat.hall_id != event.hall_id for seat in seats):
        raise ValueError("Некоторые места не относятся к залу этого сеанса")

    order = Order(
        viewer_id=viewer_id,
        admin_id=admin_id,
        status="booked",
        total_price=price_per_seat * len(seat_ids),
    )
    session.add(order)
    session.flush()

    for seat_id in seat_ids:
        session.add(Ticket(
            order_id=order.id, event_id=event_id, seat_id=seat_id,
            price=price_per_seat, status="booked",
        ))

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ValueError("Одно из выбранных мест уже забронировано на этот сеанс")

    session.refresh(order)
    return order


def cancel_order(session: Session, order_id: int) -> Order:
    """Сценарий 5: отмена всего заказа целиком (мягкое удаление — смена статуса, не DELETE)."""
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError("Заказ не найден")
    order.status = "cancelled"
    for ticket in order.tickets:
        ticket.status = "cancelled"
    session.commit()
    session.refresh(order)
    return order


def cancel_tickets(session: Session, order_id: int, ticket_ids: list[int]) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError("Заказ не найден")

    to_cancel = [t for t in order.tickets if t.id in ticket_ids]
    if not to_cancel:
        raise ValueError("Ни один из указанных билетов не относится к этому заказу")

    for ticket in to_cancel:
        if ticket.status == "cancelled":
            continue  # уже отменён
        ticket.status = "cancelled"

    active_tickets = [t for t in order.tickets if t.status != "cancelled"]
    order.total_price = sum((t.price for t in active_tickets), Decimal("0"))
    if not active_tickets:
        order.status = "cancelled"

    session.commit()
    session.refresh(order)
    return order


def _count_tickets(session: Session, event_id: int, active_only: bool = True) -> int:
    stmt = select(func.count(Ticket.id)).where(Ticket.event_id == event_id)
    if active_only:
        stmt = stmt.where(Ticket.status != "cancelled")
    return session.scalar(stmt) or 0


def update_performance(
        session: Session,
        performance_id: int,
        title: Optional[str] = None,
        genre: Optional[str] = None,
        duration: Optional[int] = None,
) -> Performance:
    """
    Редактирование постановки (сценарий 4). Меняются только переданные
    поля; None означает «не менять».
    """
    performance = session.get(Performance, performance_id)
    if performance is None:
        raise ValueError("Постановка не найдена")
    if duration is not None and duration <= 0:
        raise ValueError("Продолжительность должна быть положительной")

    if title is not None:
        performance.title = title
    if genre is not None:
        performance.genre = genre
    if duration is not None:
        performance.duration = duration

    session.commit()
    session.refresh(performance)
    return performance


def update_event(
        session: Session,
        event_id: int,
        event_time: Optional[datetime] = None,
        hall_id: Optional[int] = None,
) -> Event:
    """
    Редактирование сеанса: время и/или зал (сценарий 4). None означает
    «не менять». Зал нельзя сменить, если на сеанс уже есть активные билеты:
    их места привязаны к старому залу.
    """
    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")

    if hall_id is not None and hall_id != event.hall_id:
        if session.get(Hall, hall_id) is None:
            raise ValueError("Зал не найден")
        if _count_tickets(session, event_id) > 0:
            raise ValueError("Нельзя сменить зал: на сеанс уже есть активные билеты")
        event.hall_id = hall_id

    if event_time is not None:
        event.event_time = event_time

    session.commit()
    session.refresh(event)
    return event


def delete_event(session: Session, event_id: int) -> None:
    """
    Удаление сеанса. Разрешено только если по сеансу нет ни одного билета,
    даже отменённого: иначе потеряется история заказов.
    """
    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")
    if _count_tickets(session, event_id) > 0:
        raise ValueError("Нельзя удалить сеанс: на него есть активные билеты")
    if _count_tickets(session, event_id, active_only=False) > 0:
        raise ValueError("Нельзя удалить сеанс: по нему есть история отменённых билетов")

    session.delete(event)
    session.commit()


def delete_performance(session: Session, performance_id: int) -> None:
    """Удаление постановки. Разрешено только если у неё нет сеансов."""
    performance = session.get(Performance, performance_id)
    if performance is None:
        raise ValueError("Постановка не найдена")
    has_events = session.scalar(
        select(func.count(Event.id)).where(Event.performance_id == performance_id)
    )
    if has_events:
        raise ValueError("Нельзя удалить постановку: у неё есть сеансы, сначала удалите их")

    session.delete(performance)
    session.commit()


def get_viewer_orders(session: Session, viewer_id: int) -> list[Order]:
    stmt = (
        select(Order)
        .where(Order.viewer_id == viewer_id)
        .options(
            joinedload(Order.tickets).joinedload(Ticket.event).joinedload(Event.performance),
            joinedload(Order.tickets).joinedload(Ticket.seat),
        )
    )
    return session.scalars(stmt).unique().all()


def get_viewer_by_email(session: Session, email: str) -> Optional[Viewer]:
    """Сценарий 1: регистрация зрителя (поиск по email)"""
    return session.scalar(select(Viewer).where(Viewer.email == email.strip().lower()))


def get_free_seats(session: Session, event_id: int) -> list[Seat]:
    """Сценарий 2: Бронирование нескольких билетов"""
    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")

    taken_seat_ids = select(Ticket.seat_id).where(
        Ticket.event_id == event_id, Ticket.status != "cancelled"
    )
    stmt = select(Seat).where(
        Seat.hall_id == event.hall_id,
        Seat.id.notin_(taken_seat_ids),
    )
    return session.scalars(stmt).all()

def get_hall_seats_with_status(session: Session, event_id: int) -> list[tuple[Seat, bool]]:

    event = session.get(Event, event_id)
    if event is None:
        raise ValueError("Событие не найдено")

    taken_seat_ids = set(session.scalars(
        select(Ticket.seat_id).where(
            Ticket.event_id == event_id, Ticket.status != "cancelled"
        )
    ).all())

    seats = session.scalars(
        select(Seat)
        .where(Seat.hall_id == event.hall_id)
        .order_by(Seat.row_number, Seat.seat_number)
    ).all()

    return [(seat, seat.id not in taken_seat_ids) for seat in seats]

def get_theaters(session: Session) -> list[Theater]:
    return session.scalars(select(Theater).order_by(Theater.name)).all()


def get_halls(session: Session, theater_id: Optional[int] = None) -> list[Hall]:
    stmt = select(Hall).order_by(Hall.name)
    if theater_id is not None:
        stmt = stmt.where(Hall.theater_id == theater_id)
    return session.scalars(stmt).all()


def get_administrators(session: Session) -> list[Administrator]:
    return session.scalars(select(Administrator).order_by(Administrator.fio)).all()


def get_genres(session: Session) -> list[str]:
    """Жанры, которые реально есть в репертуаре (для выбора фильтра)."""
    stmt = (
        select(Performance.genre)
        .where(Performance.genre.is_not(None))
        .distinct()
        .order_by(Performance.genre)
    )
    return session.scalars(stmt).all()


def get_performances(session: Session, genre: Optional[str] = None) -> list[Performance]:
    """Репертуар, при необходимости отфильтрованный по жанру."""
    stmt = select(Performance).order_by(Performance.title)
    if genre is not None:
        stmt = stmt.where(Performance.genre == genre)
    return session.scalars(stmt).all()


def get_events(
        session: Session,
        performance_id: Optional[int] = None,
        theater_id: Optional[int] = None,
        genre: Optional[str] = None,
        upcoming_only: bool = True,
) -> list[Event]:
    """Сценарий 2: Бронирование нескольких билетов"""
    stmt = (
        select(Event)
        .join(Event.performance)
        .join(Event.hall)
        .options(
            contains_eager(Event.performance),
            contains_eager(Event.hall).joinedload(Hall.theater),
        )
        .order_by(Event.event_time)
    )
    if performance_id is not None:
        stmt = stmt.where(Event.performance_id == performance_id)
    if theater_id is not None:
        stmt = stmt.where(Hall.theater_id == theater_id)
    if genre is not None:
        stmt = stmt.where(Performance.genre == genre)
    if upcoming_only:
        stmt = stmt.where(Event.event_time >= datetime.now())
    return session.scalars(stmt).unique().all()