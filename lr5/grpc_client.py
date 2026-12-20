
import os
import grpc
import seating_pb2_grpc

SEAT_ADVISOR_ADDR = os.getenv("SEAT_ADVISOR_ADDR", "localhost:50051")
_channel = grpc.insecure_channel(SEAT_ADVISOR_ADDR)

def get_seat_advisor():
    yield seating_pb2_grpc.SeatAdvisorStub(_channel)