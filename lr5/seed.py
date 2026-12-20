import random
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session

from db import SessionLocal, engine
from models import (
    Base, Theater, Hall, Seat, Administrator, 
    Performance, Event, Viewer, Order, Ticket
)
from crud import get_password_hash
def seed():
 
    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        if session.query(Theater).first() is not None:
            print("База уже заполнена")
            return
     

        admin1 = Administrator(fio="Смирнов Алексей Викторович", role="chief_administrator")
        admin2 = Administrator(fio="Петрова Елена Сергеевна", role="box_office_operator")
        session.add_all([admin1, admin2])
        session.flush()

        theater_opera = Theater(name="Театр оперы и балета", address="г. Самара, пл. Куйбышева, 1")
        session.add(theater_opera)
        session.flush()

        hall_opera_big = Hall(theater_id=theater_opera.id, name="Большой зал", capacity=20)
        hall_opera_small = Hall(theater_id=theater_opera.id, name="Малый зал", capacity=10)
        session.add_all([hall_opera_big, hall_opera_small])
        session.flush()

        for row in range(1, 3):
            for num in range(1, 11):
                session.add(Seat(hall_id=hall_opera_big.id, row_number=row, seat_number=num))
        for num in range(1, 11):
            session.add(Seat(hall_id=hall_opera_small.id, row_number=1, seat_number=num))

        theater_drama = Theater(name="Театр драмы им. Горького", address="г. Самара, пл. Чапаева, 1")
        session.add(theater_drama)
        session.flush()

        hall_drama_main = Hall(theater_id=theater_drama.id, name="Основная сцена", capacity=20)
        session.add(hall_drama_main)
        session.flush()

        for row in range(1, 3):
            for num in range(1, 11):
                session.add(Seat(hall_id=hall_drama_main.id, row_number=row, seat_number=num))

        theater_samart = Theater(name="Самарт", address="г. Самара, ул. Льва Толстого, 109")
        session.add(theater_samart)
        session.flush()

        hall_samart = Hall(theater_id=theater_samart.id, name="Главный зал Самарта", capacity=15)
        session.add(hall_samart)
        session.flush()

        for row in range(1, 4):
            for num in range(1, 6):
                session.add(Seat(hall_id=hall_samart.id, row_number=row, seat_number=num))

        perf_carmen = Performance(title="Кармен", genre="опера", duration=160, admin_id=admin1.id)
        perf_swan = Performance(title="Лебединое озеро", genre="балет", duration=135, admin_id=admin1.id)
        perf_metel = Performance(title="Метель", genre="драма", duration=90, admin_id=admin2.id)
        perf_onegin_opera = Performance(title="Евгений Онегин", genre="опера", duration=150, admin_id=admin1.id)

        perf_onegin_drama = Performance(title="Евгений Онегин", genre="драма", duration=140, admin_id=admin2.id)
        perf_cuckoo = Performance(title="Полет над гнездом кукушки", genre="драма", duration=150, admin_id=admin1.id)
        perf_zori = Performance(title="А зори здесь тихие", genre="драма", duration=130, admin_id=admin2.id)

        perf_buratino = Performance(title="Буратино", genre="сказка", duration=110, admin_id=admin2.id)
        perf_parusa = Performance(title="Алые паруса", genre="мелодрама", duration=120, admin_id=admin1.id)

        session.add_all([
            perf_carmen, perf_swan, perf_metel, perf_onegin_opera,
            perf_onegin_drama, perf_cuckoo, perf_zori,
            perf_buratino, perf_parusa
        ])
        session.flush()

        now = datetime.now()
        event_carmen = Event(performance_id=perf_carmen.id, hall_id=hall_opera_big.id, event_time=now + timedelta(days=2, hours=18), admin_id=admin1.id)
        event_swan = Event(performance_id=perf_swan.id, hall_id=hall_opera_big.id, event_time=now + timedelta(days=4, hours=19), admin_id=admin1.id)
        event_zori = Event(performance_id=perf_zori.id, hall_id=hall_drama_main.id, event_time=now + timedelta(days=6, hours=18), admin_id=admin2.id)
        event_buratino = Event(performance_id=perf_buratino.id, hall_id=hall_samart.id, event_time=now + timedelta(days=2, hours=12), admin_id=admin2.id)

        session.add_all([event_carmen, event_swan, event_zori, event_buratino])
        session.flush()

        viewer1 = Viewer(
            fio="Иванов Иван Иванович", 
            email="ivanov@example.com", 
            password_hash=get_password_hash("123456")
        )
        viewer2 = Viewer(
            fio="Смирнова Анна Петровна", 
            email="annasmirnova@example.com", 
            password_hash=get_password_hash("123456")
        )
        session.add_all([viewer1, viewer2])
        session.flush()

        # order1 = Order(viewer_id = viewer1.id, admin_id = admin1.id,  total_price = "1500")
        # session.add(order1)
        # session.flush()

        session.commit()
        
if __name__ == "__main__":
    seed()
