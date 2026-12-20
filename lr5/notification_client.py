import asyncio
import json
import os
import sys

import websockets

WS_URL = os.getenv("NOTIFICATION_WS_URL", "ws://localhost:8001/ws/notifications")


async def main() -> None:
    while True:
        try:
            print(f"[Client] Подключаюсь к {WS_URL}...")
            async with websockets.connect(WS_URL) as ws:
                print("[Client] Подключено! Жду уведомлений (Ctrl+C для выхода)...")
                async for message in ws:
                    data = json.loads(message)
                    print(f"\n[УВЕДОМЛЕНИЕ] {data.get('title')}: {data.get('message')}")
        except asyncio.CancelledError:
            break
        except Exception as exc:
            print(f"[Client] Нет связи ({exc}), повтор через 3 сек...")
            await asyncio.sleep(3)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[Client] Клиент остановлен.")
        sys.exit(0)
