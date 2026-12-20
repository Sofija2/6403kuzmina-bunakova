import json
import os

import aio_pika

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
QUEUE_NAME = os.getenv("RABBITMQ_QUEUE", "notifications")


async def send_event(event_type: str, data: dict) -> None:
    """Отправляет событие в очередь RabbitMQ."""
    payload = {"event_type": event_type, "data": data}
    body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")

    try:
        connection = await aio_pika.connect_robust(RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue(QUEUE_NAME, durable=True)
            await channel.default_exchange.publish(
                aio_pika.Message(body=body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
                routing_key=QUEUE_NAME,
            )
            print(f"[API -> RabbitMQ] Отправлено событие '{event_type}': {body.decode('utf-8')}")
    except Exception as exc:
        print(f"[API -> RabbitMQ] Ошибка отправки '{event_type}': {exc}")
