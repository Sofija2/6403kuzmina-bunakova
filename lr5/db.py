import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
engine = create_engine(DATABASE_URL, echo=False, future=True) # подключение к бд
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True) # фабрика сессий
