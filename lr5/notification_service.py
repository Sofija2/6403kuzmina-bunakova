import asyncio
import json
import os
from contextlib import asynccontextmanager

import aio_pika
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
import uvicorn

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
QUEUE_NAME = os.getenv("RABBITMQ_QUEUE", "notifications")
NOTIFICATION_PORT = int(os.getenv("NOTIFICATION_PORT", "8001"))

clients: list[WebSocket] = []
ready = asyncio.Event()


def build_notification(event_payload: dict) -> str:
    event_type = event_payload.get("event_type", "unknown")
    data = event_payload.get("data", {})

    if event_type == "order_created":
        title = "Заказ оформлен"
        text = f"Заказ #{data.get('order_id')} создан (сеанс #{data.get('event_id')}, сумма {data.get('total_price')} руб.)"
    elif event_type == "order_cancelled":
        title = "Заказ отменён"
        text = f"Заказ #{data.get('order_id')} полностью отменён."
    elif event_type == "tickets_cancelled":
        title = "Частичная отмена билетов"
        text = f"В заказе #{data.get('order_id')} отменены билеты {data.get('cancelled_ticket_ids')}."
    elif event_type == "event_created":
        title = "Новый сеанс"
        text = f"Добавлен сеанс #{data.get('event_id')} на {data.get('event_time')}."
    elif event_type == "event_updated":
        title = "Изменение расписания"
        text = f"Сеанс #{data.get('event_id')} обновлён: зал #{data.get('hall_id')}, время {data.get('event_time')}."
    else:
        title = "Уведомление"
        text = f"Событие: {event_type}"

    return json.dumps({"title": title, "message": text, "event_type": event_type}, ensure_ascii=False)


async def consume_rabbitmq() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                queue = await channel.declare_queue(QUEUE_NAME, durable=True)
                print(f"[RabbitMQ -> NotificationService] Слушаю очередь '{QUEUE_NAME}'...")

                async with queue.iterator() as queue_iter:
                    ready.set()
                    async for message in queue_iter:
                        async with message.process():
                            raw_text = message.body.decode("utf-8")
                            print(f"[RabbitMQ -> NotificationService] Получено: {raw_text}")

                            notification_json = build_notification(json.loads(raw_text))
                            for ws in list(clients):
                                try:
                                    await ws.send_text(notification_json)
                                except Exception:
                                    if ws in clients:
                                        clients.remove(ws)

                            print(f"[NotificationService -> WebSocket] Отправлено ({len(clients)} клиентам)")
        except asyncio.CancelledError:
            break
        except Exception as exc:
            ready.clear()
            print(f"[NotificationService] Ошибка RabbitMQ ({exc}), повтор через 3 сек...")
            await asyncio.sleep(3)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(consume_rabbitmq())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Theater Notification Service", lifespan=lifespan)


@app.get("/health")
def health():
    if not ready.is_set():
        raise HTTPException(503, "Нет подключения к очереди RabbitMQ")
    return {"status": "ok", "clients": len(clients)}


@app.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)
    print(f"[NotificationService] Клиент подключился. Всего: {len(clients)}")
    try:
        while True:
            await websocket.receive_text()
    except (WebSocketDisconnect, Exception):
        if websocket in clients:
            clients.remove(websocket)
        print(f"[NotificationService] Клиент отключился. Всего: {len(clients)}")


if __name__ == "__main__":
    uvicorn.run("notification_service:app", host="0.0.0.0", port=NOTIFICATION_PORT, reload=False)
