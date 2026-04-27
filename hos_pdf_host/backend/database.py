from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hos_calculator.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    dob = Column(String, nullable=True)
    license_number = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    location = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TripHistory(Base):
    __tablename__ = "trip_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    current_location = Column(String, nullable=False)
    pickup_location = Column(String, nullable=False)
    dropoff_location = Column(String, nullable=False)
    total_distance = Column(Float, nullable=False)
    total_drive_time = Column(Float, nullable=False)
    total_time = Column(Float, nullable=False)
    fuel_stops = Column(Integer, default=0)
    cycle_used = Column(Float, default=0)
    schedule_type = Column(String, default="70h_8d")
    timeline = Column(Text, nullable=True)  # JSON string
    estimated_completion = Column(DateTime, nullable=True)
    hos_compliant = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class DailyLog(Base):
    __tablename__ = "daily_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    date = Column(String, nullable=False)  # YYYY-MM-DD
    shift_start = Column(DateTime, nullable=False)
    shift_end = Column(DateTime, nullable=False)
    driving_hours = Column(Float, default=0)
    break_hours = Column(Float, default=0)
    location = Column(String, nullable=True)
    time_zone = Column(String, default="Asia/Kolkata")
    compliance_status = Column(String, default="compliant")  # compliant, warning, violation
    created_at = Column(DateTime, default=datetime.utcnow)

class WeeklyLog(Base):
    __tablename__ = "weekly_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    week_start_date = Column(String, nullable=False)  # YYYY-MM-DD
    schedule_type = Column(String, default="70h_8d")
    daily_hours = Column(Text, nullable=True)  # JSON string of daily hours
    rolling_totals = Column(Text, nullable=True)  # JSON string of rolling totals
    max_rolling_total = Column(Float, default=0)
    compliance_status = Column(String, default="compliant")  # compliant, warning, violation
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()