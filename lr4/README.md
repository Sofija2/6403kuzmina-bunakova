# Лабораторная работа №4 — Асинхронный обмен сообщениями и уведомления в реальном времени

Проект продолжает систему бронирования билетов в театр (ЛР1–ЛР3) и добавляет событийно-ориентированную систему уведомлений на базе **RabbitMQ** и **WebSocket**.

## Компоненты системы (отдельные процессы)

1. **PostgreSQL** (`theater_db`) — реляционная база данных.
2. **gRPC Service** (`seat_server.py`, порт `50051`) — сервис расчёта статистики и свободных мест зала (ЛР3).
3. **API Service** (`main.py`, порт `8000`) — REST API на FastAPI; при значимых событиях (`order_created`, `order_cancelled`, `tickets_cancelled`, `event_created`, `event_updated`) отправляет JSON-сообщения в очередь `notifications` (RabbitMQ) через `rabbitmq_publisher.py`.
4. **RabbitMQ** (порты `5672` / `15672`) — брокер сообщений.
5. **Notification Service** (`notification_service.py`, порт `8001`) — подписывается на очередь `notifications` в RabbitMQ, формирует пользовательские уведомления и рассылает их подключённым клиентам по WebSocket (`/ws/notifications`).
6. **Notification Client** (`notification_client.py`) — консольное клиентское приложение, подключающееся к WebSocket-серверу и отображающее уведомления в реальном времени.

## Запуск

### 1. Запуск RabbitMQ
Например, через Docker:
```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:4-management
```
Или локально установленная служба RabbitMQ на порту `5672`.

### 2. Запуск gRPC-сервиса (терминал 1)
```powershell
cd lr4
.\.venv\Scripts\python.exe seat_server.py
```

### 3. Запуск API Service (терминал 2)
```powershell
cd lr4
.\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8000
```

### 4. Запуск Notification Service (терминал 3)
```powershell
cd lr4
.\.venv\Scripts\python.exe notification_service.py
```

### 5. Запуск клиентского приложения уведомлений (терминал 4)
```powershell
cd lr4
.\.venv\Scripts\python.exe notification_client.py
```

## Проверка работы

При отправке HTTP-запроса в API Service (например, `POST http://localhost:8000/orders/`, `DELETE http://localhost:8000/orders/{order_id}`, `POST http://localhost:8000/events/`):
1. **API Service** сохраняет изменения в PostgreSQL и выводит в консоль лог публикации события в RabbitMQ (`[API -> RabbitMQ] Опубликовано событие ...`).
2. **Notification Service** получает сообщение из очереди RabbitMQ, формирует уведомление и отправляет его по WebSocket (`[RabbitMQ -> NotificationService]` и `[NotificationService -> WebSocket]`).
3. **Notification Client** мгновенно отображает полученное уведомление в консоли.
