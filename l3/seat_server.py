from concurrent import futures
import grpc
import seating_pb2
import seating_pb2_grpc

GRPC_PORT = 50051


class SeatAdvisorServicer(seating_pb2_grpc.SeatAdvisorServicer):
    def GetHallStats(self, request, context):
        print(f"[gRPC] Получен запрос GetHallStats для сеанса event_id={request.event_id}, мест в запросе: {len(request.seats)}")

        total = len(request.seats)
        free_ids = [s.seat_id for s in request.seats if s.is_free]
        free_count = len(free_ids)
        busy_count = total - free_count
        occupancy = round((busy_count / total) * 100, 1) if total > 0 else 0.0

        print(f"[gRPC] Статистика для event_id={request.event_id}: всего={total}, свободно={free_count}, занято={busy_count}, занятость={occupancy}%")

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

    #всю логику на джерписи получше изучить стап