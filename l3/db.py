import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:321223@localhost:5432/theater_db",
)
engine = create_engine(DATABASE_URL, echo=False, future=True) # подключение к бд
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True) # фабрика сессий
