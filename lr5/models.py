from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    String, SmallInteger, ForeignKey, Numeric, DateTime,
    UniqueConstraint, Index, text, func
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Theater(Base):
    __tablename__ = "theaters"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)

    halls: Mapped[List["Hall"]] = relationship(
        back_populates="theater", cascade="all, delete-orphan"
    )
    def __repr__(self) -> str:
        return f"Theater(id={self.id}, name={self.name!r})"

class Hall(Base):
    __tablename__ = "halls"

    id: Mapped[int] = mapped_column(primary_key=True)
    theater_id: Mapped[int] = mapped_column(
        ForeignKey("theaters.id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    capacity: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    theater: Mapped["Theater"] = relationship(back_populates="halls")
    seats: Mapped[List["Seat"]] = relationship(
        back_populates="hall", cascade="all, delete-orphan"
    )
    events: Mapped[List["Event"]] = relationship(back_populates="hall")

    def __repr__(self) -> str:
        return f"Hall(id={self.id}, name={self.name!r})"

class Performance(Base):
    __tablename__ = "performances"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    genre: Mapped[str] = mapped_column(String(100), nullable=True)
    duration: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    admin_id: Mapped[int] = mapped_column(ForeignKey("administrators.id"), nullable=False)

    admin: Mapped["Administrator"] = relationship(back_populates="performances")
    events: Mapped[List["Event"]] = relationship(back_populates="performance")

class Seat(Base):
    __tablename__ = "seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    hall_id: Mapped[int] = mapped_column(
        ForeignKey("halls.id", ondelete="CASCADE"), nullable=False
    )
    row_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    seat_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    hall: Mapped["Hall"] = relationship(back_populates="seats")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="seat")

    __table_args__ = (
        UniqueConstraint(
            "hall_id", "row_number", "seat_number",
            name="uq_seat_hall_row_number"
        ),
    )


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    performance_id: Mapped[int] = mapped_column(
        ForeignKey("performances.id"), nullable=False
    )
    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id"), nullable=False)
    admin_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("administrators.id"), nullable=True
    )

    performance: Mapped["Performance"] = relationship(back_populates="events")
    hall: Mapped["Hall"] = relationship(back_populates="events")
    admin: Mapped[Optional["Administrator"]] = relationship(back_populates="events")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="event")


class Viewer(Base):
    __tablename__ = "viewers"

    id: Mapped[int] = mapped_column(primary_key=True)
    fio: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    orders: Mapped[List["Order"]] = relationship(back_populates="viewer")


class Administrator(Base):
    __tablename__ = "administrators"

    id: Mapped[int] = mapped_column(primary_key=True)
    fio: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)

    performances: Mapped[List["Performance"]] = relationship(back_populates="admin")
    events: Mapped[List["Event"]] = relationship(back_populates="admin")
    orders: Mapped[List["Order"]] = relationship(back_populates="admin")

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    viewer_id: Mapped[int] = mapped_column(ForeignKey("viewers.id"), nullable=False)
    admin_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("administrators.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="booked")
    total_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    viewer: Mapped["Viewer"] = relationship(back_populates="orders")
    admin: Mapped[Optional["Administrator"]] = relationship(back_populates="orders")
    tickets: Mapped[List["Ticket"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), nullable=False)
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id"), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="booked")

    order: Mapped["Order"] = relationship(back_populates="tickets")
    event: Mapped["Event"] = relationship(back_populates="tickets")
    seat: Mapped["Seat"] = relationship(back_populates="tickets")

    __table_args__ = (
        Index(
            "uq_ticket_event_seat_active",
            "event_id", "seat_id",
            unique=True,
            postgresql_where=text("status != 'cancelled'")
        ),
    )

