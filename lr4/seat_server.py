from concurrent import futures

import grpc

from db import SessionLocal
import crud
import seating_pb2
import seating_pb2_grpc

GRPC_PORT = 50051


class SeatAdvisorServicer(seating_pb2_grpc.SeatAdvisorServicer):
    def GetHallStats(self, request, context):
        print(f"[gRPC] Получен запрос GetHallStats: event_id={request.event_id}")

        try:
            with SessionLocal() as session:
                seats_with_status = crud.get_hall_seats_with_status(session, request.event_id)
                total = len(seats_with_status)
                free_ids = [seat.id for seat, is_free in seats_with_status if is_free]
        except ValueError as e:
            print(f"[gRPC] Сеанс не найден: event_id={request.event_id}")
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(str(e))
            return seating_pb2.StatsResponse()

        print(f"[gRPC] Прочитано из БД: {total} мест")

        free_count = len(free_ids)
        busy_count = total - free_count
        occupancy = round((busy_count / total) * 100, 1) if total > 0 else 0.0

        print(f"[gRPC] Статистика для event_id={request.event_id}: "
              f"всего={total}, свободно={free_count}, занято={busy_count}, занятость={occupancy}%")

        return seating_pb2.StatsResponse(
            total_seats=total,
            free_seats=free_count,
            busy_seats=busy_count,
            occupancy_percent=occupancy,
            free_seat_ids=free_ids,
        )


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    seating_pb2_grpc.add_SeatAdvisorServicer_to_server(SeatAdvisorServicer(), server)
    server.add_insecure_port(f"[::]:{GRPC_PORT}")
    server.start()
    print(f"gRPC SeatAdvisor запущен на порту {GRPC_PORT}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
