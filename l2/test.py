import sys
from datetime import datetime, timedelta
from decimal import Decimal

from db import SessionLocal
from models import *
from crud import *

def run_scenario_1(session):
    print("Сценарий 1: Регистрация зрителя")
    viewer = create_viewer(session, fio="Тестовый Зритель", email="user@example.com")
    print(f"Зритель зарегистрирован: {viewer.fio}, Email: {viewer.email}, ID: {viewer.id}")
    
    found = get_viewer_by_email(session, "user@example.com")
    print(f"Поиск по Email прошел успешно. Найден: {found.fio}\n")

def run_scenario_2(session):
    print("Сценарий 2: Бронирование билетов")
    viewer = session.query(Viewer).first()
    if not viewer:
        print("Нет зрителей в БД")
        return
            
    events = get_events(session)
    if not events:
        print("Нет доступных сеансов в БД.")
        return
    target_event = events[0]
    print(f"Выбран сеанс: '{target_event.performance.title}' в зале '{target_event.hall.name}'")
    
    free_seats = get_free_seats(session, target_event.id)
    print(f"Найдено свободных мест: {len(free_seats)}")
    
    if len(free_seats) >= 2:
        seat_ids = [free_seats[0].id, free_seats[1].id]
        admin = session.query(Administrator).first()
        admin_id = admin.id if admin else None
        order = book_tickets(
            session=session,
            viewer_id=viewer.id,
            event_id=target_event.id,
            seat_ids=seat_ids,
            price_per_seat=Decimal("1200.00"),
            admin_id=admin_id
        )
        print(f"Заказ #{order.id} оформлен. Статус: {order.status}. Итого: {order.total_price} руб.\n")
    else:
        print("Недостаточно мест для бронирования\n")

def run_scenario_3(session):
    print("Сценарий 3: Просмотр истории заказов")
    viewer = session.query(Viewer).join(Order).first()
    if not viewer:
        print("Нет зрителей с заказами")
        return
            
    orders = get_viewer_orders(session, viewer.id)
    print(f"История зрителя '{viewer.fio}': найдено {len(orders)} заказов.")
    for ord_item in orders:
        print(f"Заказ #{ord_item.id}, Статус: {ord_item.status}, Сумма: {ord_item.total_price} руб")
        for t in ord_item.tickets:
            print(f"Билет #{t.id}: Ряд {t.seat.row_number}, Место {t.seat.seat_number} ({t.price} руб)")
    print()

def run_scenario_4(session):
    print("Сценарий 4: Администрирование репертуара")
    admin = session.query(Administrator).first()
    if not admin:
        print("Ошибка: Нет администраторов в БД")
        return
        
    perf = create_performance(
        session=session,
        title="Новая тестовая постановка",
        genre="драма",
        duration=120,
        admin_id=admin.id
    )
    print(f"Добавлена постановка: '{perf.title}' (ID: {perf.id})")
    
    updated_perf = update_performance(session, perf.id, duration=140)
    print(f"Длительность постановки изменена на {updated_perf.duration} минут")
    
    hall = session.query(Hall).first()
    new_time = datetime.now() + timedelta(days=5)
    event = create_event(
        session=session,
        performance_id=updated_perf.id,
        hall_id=hall.id,
        event_time=new_time,
        admin_id=admin.id
    )
    print(f"Сформирован сеанс на {event.event_time.strftime('%Y-%m-%d %H:%M')}")
    
    updated_event = update_event_time(session, event.id, new_time + timedelta(hours=3))
    print(f"Время сеанса перенесено на {updated_event.event_time.strftime('%Y-%m-%d %H:%M')}\n")

def run_scenario_5(session):
    print("Сценарий 5: Отмена билетов и заказов")
    order = session.query(Order).filter(Order.status == "booked").first()
    if not order:
        print("Ошибка: Нет активных заказов для отмены")
        return
            
    if len(order.tickets) > 1:
        ticket_id = order.tickets[0].id
        print(f"Частичная отмена: возврат билета #{ticket_id} из заказа #{order.id}")
        cancel_tickets(session, order.id, [ticket_id])
        print(f"Новый статус заказа: {order.status}, Сумма: {order.total_price} руб.")
        
    print(f"Полная отмена заказа #{order.id}")
    cancel_order(session, order.id)
    print(f"Итоговый статус заказа: {order.status}\n")

def main():
    args = sys.argv[1:]
    
    with SessionLocal() as session:
        if not args or "all" in args:
            run_scenario_1(session)
            run_scenario_2(session)
            run_scenario_3(session)
            run_scenario_4(session)
            run_scenario_5(session)
        else:
            print(f"ЗАПУСК СЦЕНАРИЕВ: {', '.join(args)}\n")
            for arg in args:
                if arg == "1":
                    run_scenario_1(session)
                elif arg == "2":
                    run_scenario_2(session)
                elif arg == "3":
                    run_scenario_3(session)
                elif arg == "4":
                    run_scenario_4(session)
                elif arg == "5":
                    run_scenario_5(session)
                else:
                    print(f"Неизвестный параметр: {arg}")

if __name__ == "__main__":
    main()