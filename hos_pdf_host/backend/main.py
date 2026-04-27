from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import math
import requests
import os
import json
from sqlalchemy.orm import Session

from database import get_db, User, TripHistory, DailyLog, WeeklyLog
from auth import verify_password, get_password_hash, create_access_token, verify_token

app = FastAPI(title="HOS Calculator & Tracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# HOS Constants
DAILY_DRIVING_LIMIT = 11  # hours
DAILY_WINDOW_LIMIT = 14   # hours
BREAK_REQUIREMENT = 8     # hours driving requires 30 min break
BREAK_DURATION = 0.5      # hours
WEEKLY_70_8_LIMIT = 70    # hours
WEEKLY_60_7_LIMIT = 60    # hours

# Business assumptions
FUEL_INTERVAL = 1000  # miles
PICKUP_TIME = 1  # hours
DROPOFF_TIME = 1  # hours

OPENROUTESERVICE_API_KEY = os.getenv("OPENROUTESERVICE_API_KEY")

# City coordinates mapping for Indian cities
CITY_COORDINATES = {
    'indore': '75.8577,22.7196',
    'mumbai': '72.8777,19.0760',
    'bangalore': '77.5946,12.9716',
    'delhi': '77.2090,28.6139',
    'hyderabad': '78.4711,17.3850',
    'pune': '73.8479,18.5204',
    'ahmedabad': '72.5428,23.0225',
    'kolkata': '88.3639,22.5726',
    'chennai': '80.2707,13.0827',
    'jaipur': '75.7873,26.9124',
    'lucknow': '80.9462,26.8467',
    'chandigarh': '76.7794,30.7333',
    'kochi': '76.2673,9.9312',
    'nagpur': '79.0882,21.1458',
    'surat': '72.8479,21.1703',
}

# Pydantic models
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    full_name: Optional[str] = None
    dob: Optional[str] = None
    license_number: Optional[str] = None
    company_name: Optional[str] = None
    location: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    dob: Optional[str] = None
    license_number: Optional[str] = None
    company_name: Optional[str] = None
    location: Optional[str] = None
    created_at: datetime

class TripRequest(BaseModel):
    current_location: str  # "lat,lng" or address
    pickup_location: str   # "lat,lng" or address
    dropoff_location: str  # "lat,lng" or address
    cycle_used: float      # hours already used in current cycle
    schedule_type: str = "70h_8d"  # "60h_7d" or "70h_8d"

class DailyLogRequest(BaseModel):
    date: str  # YYYY-MM-DD
    shift_start: str  # ISO datetime string
    shift_end: str    # ISO datetime string
    driving_hours: float
    break_hours: float = 0
    location: Optional[str] = None
    time_zone: str = "Asia/Kolkata"

class WeeklyLogRequest(BaseModel):
    week_start_date: str  # YYYY-MM-DD
    schedule_type: str = "70h_8d"
    daily_hours: List[float]

# Authentication dependency
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    username = verify_token(token)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

# Utility functions
def resolve_location(loc: str) -> str:
    """Convert address/city name to coordinates if needed."""
    loc_lower = loc.lower().strip()

    # Check if it's a known city name
    if loc_lower in CITY_COORDINATES:
        return CITY_COORDINATES[loc_lower]

    # Check if it's already coordinates
    if ',' in loc:
        return loc

    # Try to find partial match
    for city, coords in CITY_COORDINATES.items():
        if city in loc_lower or loc_lower in city:
            return coords

    # If not found, return as is and let the route calculation handle it
    return loc

def parse_coordinates(coord: str):
    parts = [p.strip() for p in coord.split(',')]
    if len(parts) != 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c * 0.621371

def estimate_route(start: str, end: str):
    start_coords = parse_coordinates(start)
    end_coords = parse_coordinates(end)
    if start_coords is None or end_coords is None:
        raise ValueError("Invalid coordinate format for route estimation")

    lat1, lon1 = start_coords[1], start_coords[0]
    lat2, lon2 = end_coords[1], end_coords[0]
    distance_miles = haversine_distance(lat1, lon1, lat2, lon2)
    duration_hours = distance_miles / 55.0

    return {
        "distance": round(distance_miles, 2),
        "duration": round(duration_hours, 2),
        "route": [
            [start_coords[0], start_coords[1]],
            [end_coords[0], end_coords[1]]
        ]
    }

# Authentication endpoints
@app.post("/api/auth/register", response_model=Token)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    # Check if user already exists
    db_user = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    # Create new user
    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        dob=user_data.dob,
        license_number=user_data.license_number,
        company_name=user_data.company_name,
        location=user_data.location
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # Create access token
    access_token = create_access_token(data={"sub": db_user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/auth/login", response_model=Token)
async def login(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return access token."""
    user = db.query(User).filter(User.username == user_credentials.username).first()
    if not user or not verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        dob=current_user.dob,
        license_number=current_user.license_number,
        company_name=current_user.company_name,
        location=current_user.location,
        created_at=current_user.created_at
    )

@app.put("/api/auth/me")
async def update_user_profile(user_data: UserCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update user profile information."""
    # Update user fields
    for field in ['full_name', 'dob', 'license_number', 'company_name', 'location']:
        if hasattr(user_data, field) and getattr(user_data, field) is not None:
            setattr(current_user, field, getattr(user_data, field))

    # Update password if provided
    if user_data.password:
        current_user.hashed_password = get_password_hash(user_data.password)

    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)

    return {"message": "Profile updated successfully"}

# Route endpoints
@app.get("/api/route")
async def get_route(start: str, end: str):
    """Get route information using OpenRouteService (free tier)"""
    try:
        start = resolve_location(start)
        end = resolve_location(end)

        if OPENROUTESERVICE_API_KEY:
            url = "https://api.openrouteservice.org/v2/directions/driving-car"
            params = {
                "start": start,
                "end": end,
            }
            headers = {"Authorization": OPENROUTESERVICE_API_KEY}
            response = requests.get(url, params=params, headers=headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                distance_meters = data["features"][0]["properties"]["segments"][0]["distance"]
                duration_seconds = data["features"][0]["properties"]["segments"][0]["duration"]

                distance_miles = distance_meters * 0.000621371
                duration_hours = duration_seconds / 3600

                return {
                    "distance": round(distance_miles, 2),
                    "duration": round(duration_hours, 2),
                    "route": data["features"][0]["geometry"]["coordinates"]
                }
            else:
                return estimate_route(start, end)

        return estimate_route(start, end)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Route calculation error: {str(e)}")

# Trip planning endpoints
@app.post("/api/trip/plan")
async def plan_trip(trip: TripRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Plan a complete trip with HOS compliance"""
    try:
        # Resolve locations (address to coordinates)
        current_loc = resolve_location(trip.current_location)
        pickup_loc = resolve_location(trip.pickup_location)
        dropoff_loc = resolve_location(trip.dropoff_location)

        # Get routes
        pickup_route = await get_route(current_loc, pickup_loc)
        delivery_route = await get_route(pickup_loc, dropoff_loc)

        total_distance = pickup_route["distance"] + delivery_route["distance"]
        total_drive_time = pickup_route["duration"] + delivery_route["duration"]

        # Add business assumptions
        total_time = total_drive_time + PICKUP_TIME + DROPOFF_TIME

        # Calculate fuel stops
        fuel_stops = max(0, int(total_distance // FUEL_INTERVAL))

        # HOS planning logic
        timeline = []
        current_time = datetime.now()
        driving_today = trip.cycle_used
        day_start = current_time
        weekly_limit = WEEKLY_70_8_LIMIT if trip.schedule_type == "70h_8d" else WEEKLY_60_7_LIMIT
        days_limit = 8 if trip.schedule_type == "70h_8d" else 7

        # Start with pickup
        timeline.append({
            "type": "driving",
            "description": "Drive to pickup",
            "start": current_time.isoformat(),
            "duration": pickup_route["duration"],
            "distance": pickup_route["distance"]
        })
        current_time += timedelta(hours=pickup_route["duration"])
        driving_today += pickup_route["duration"]

        # Pickup time
        timeline.append({
            "type": "on_duty",
            "description": "Pickup operations",
            "start": current_time.isoformat(),
            "duration": PICKUP_TIME,
            "distance": 0
        })
        current_time += timedelta(hours=PICKUP_TIME)

        # Drive to delivery
        timeline.append({
            "type": "driving",
            "description": "Drive to delivery",
            "start": current_time.isoformat(),
            "duration": delivery_route["duration"],
            "distance": delivery_route["distance"]
        })
        current_time += timedelta(hours=delivery_route["duration"])
        driving_today += delivery_route["duration"]

        # Check HOS compliance and add breaks/rests
        if driving_today >= BREAK_REQUIREMENT:
            timeline.append({
                "type": "off_duty",
                "description": "30-minute break",
                "start": current_time.isoformat(),
                "duration": BREAK_DURATION,
                "distance": 0
            })
            current_time += timedelta(hours=BREAK_DURATION)

        # Delivery time
        timeline.append({
            "type": "on_duty",
            "description": "Delivery operations",
            "start": current_time.isoformat(),
            "duration": DROPOFF_TIME,
            "distance": 0
        })
        current_time += timedelta(hours=DROPOFF_TIME)

        # Add fuel stops if needed
        if fuel_stops > 0:
            fuel_stop_time = 0.5  # 30 minutes per fuel stop
            timeline.append({
                "type": "on_duty",
                "description": f"Fuel stop ({fuel_stops} stops)",
                "start": current_time.isoformat(),
                "duration": fuel_stops * fuel_stop_time,
                "distance": 0
            })
            current_time += timedelta(hours=fuel_stops * fuel_stop_time)

        # Save trip to database
        trip_record = TripHistory(
            user_id=current_user.id,
            current_location=trip.current_location,
            pickup_location=trip.pickup_location,
            dropoff_location=trip.dropoff_location,
            total_distance=total_distance,
            total_drive_time=total_drive_time,
            total_time=total_time,
            fuel_stops=fuel_stops,
            cycle_used=trip.cycle_used,
            schedule_type=trip.schedule_type,
            timeline=json.dumps(timeline),
            estimated_completion=current_time,
            hos_compliant=driving_today <= DAILY_DRIVING_LIMIT
        )
        db.add(trip_record)
        db.commit()

        return {
            "total_distance": round(total_distance, 2),
            "total_drive_time": round(total_drive_time, 2),
            "total_time": round(total_time, 2),
            "fuel_stops": fuel_stops,
            "timeline": timeline,
            "estimated_completion": current_time.isoformat(),
            "hos_compliant": driving_today <= DAILY_DRIVING_LIMIT,
            "trip_id": trip_record.id
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trip planning error: {str(e)}")

@app.get("/api/trip/history")
async def get_trip_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's trip history."""
    trips = db.query(TripHistory).filter(TripHistory.user_id == current_user.id).order_by(TripHistory.created_at.desc()).all()

    return [{
        "id": trip.id,
        "current_location": trip.current_location,
        "pickup_location": trip.pickup_location,
        "dropoff_location": trip.dropoff_location,
        "total_distance": trip.total_distance,
        "total_drive_time": trip.total_drive_time,
        "total_time": trip.total_time,
        "fuel_stops": trip.fuel_stops,
        "schedule_type": trip.schedule_type,
        "timeline": json.loads(trip.timeline) if trip.timeline else [],
        "estimated_completion": trip.estimated_completion.isoformat() if trip.estimated_completion else None,
        "hos_compliant": trip.hos_compliant,
        "created_at": trip.created_at.isoformat()
    } for trip in trips]

# Daily logs endpoints
@app.post("/api/daily/log")
async def save_daily_log(log_data: DailyLogRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Save daily driving log."""
    try:
        start_dt = datetime.fromisoformat(log_data.shift_start.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(log_data.shift_end.replace('Z', '+00:00'))

        if end_dt <= start_dt:
            raise HTTPException(status_code=400, detail="Shift end must be after start")

        total_shift_hours = (end_dt - start_dt).total_seconds() / 3600

        # Calculate compliance
        remaining_driving = max(0, DAILY_DRIVING_LIMIT - log_data.driving_hours)
        remaining_window = max(0, DAILY_WINDOW_LIMIT - total_shift_hours)
        break_required = log_data.driving_hours >= BREAK_REQUIREMENT
        break_compliant = not break_required or log_data.break_hours >= BREAK_DURATION

        if remaining_driving > 0 and remaining_window > 0 and break_compliant:
            status_val = "compliant"
        elif remaining_driving <= 0 or remaining_window <= 0:
            status_val = "violation"
        else:
            status_val = "warning"

        # Save to database
        daily_log = DailyLog(
            user_id=current_user.id,
            date=log_data.date,
            shift_start=start_dt,
            shift_end=end_dt,
            driving_hours=log_data.driving_hours,
            break_hours=log_data.break_hours,
            location=log_data.location,
            time_zone=log_data.time_zone,
            compliance_status=status_val
        )
        db.add(daily_log)
        db.commit()
        db.refresh(daily_log)

        return {
            "id": daily_log.id,
            "remaining_driving_hours": remaining_driving,
            "remaining_window_hours": remaining_window,
            "break_required": break_required,
            "break_compliant": break_compliant,
            "total_shift_hours": total_shift_hours,
            "compliance_status": status_val
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")

@app.get("/api/daily/logs")
async def get_daily_logs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's daily logs."""
    logs = db.query(DailyLog).filter(DailyLog.user_id == current_user.id).order_by(DailyLog.date.desc()).all()

    return [{
        "id": log.id,
        "date": log.date,
        "shift_start": log.shift_start.isoformat(),
        "shift_end": log.shift_end.isoformat(),
        "driving_hours": log.driving_hours,
        "break_hours": log.break_hours,
        "location": log.location,
        "time_zone": log.time_zone,
        "compliance_status": log.compliance_status,
        "created_at": log.created_at.isoformat()
    } for log in logs]

# Weekly logs endpoints
@app.post("/api/weekly/log")
async def save_weekly_log(log_data: WeeklyLogRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Save weekly driving log."""
    try:
        if log_data.schedule_type == "60h_7d":
            limit = 60
            days = 7
        elif log_data.schedule_type == "70h_8d":
            limit = 70
            days = 8
        else:
            raise HTTPException(status_code=400, detail="Invalid schedule type")

        if len(log_data.daily_hours) != days:
            raise HTTPException(status_code=400, detail=f"Expected {days} days, got {len(log_data.daily_hours)}")

        # Calculate rolling totals
        rolling_totals = []
        for i in range(len(log_data.daily_hours)):
            start_idx = max(0, i - (days - 1))
            rolling_total = sum(log_data.daily_hours[start_idx:i+1])
            rolling_totals.append(rolling_total)

        # Check compliance
        violations = [i for i, total in enumerate(rolling_totals) if total > limit]
        warnings = [i for i, total in enumerate(rolling_totals) if total > limit * 0.9 and total <= limit]

        compliance_status = "violation" if violations else "warning" if warnings else "compliant"

        # Save to database
        weekly_log = WeeklyLog(
            user_id=current_user.id,
            week_start_date=log_data.week_start_date,
            schedule_type=log_data.schedule_type,
            daily_hours=json.dumps(log_data.daily_hours),
            rolling_totals=json.dumps(rolling_totals),
            max_rolling_total=max(rolling_totals),
            compliance_status=compliance_status
        )
        db.add(weekly_log)
        db.commit()
        db.refresh(weekly_log)

        return {
            "id": weekly_log.id,
            "schedule_type": log_data.schedule_type,
            "weekly_limit": limit,
            "daily_hours": log_data.daily_hours,
            "rolling_totals": rolling_totals,
            "violations": violations,
            "warnings": warnings,
            "max_rolling_total": max(rolling_totals),
            "compliance_status": compliance_status
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid hours format: {str(e)}")

@app.get("/api/weekly/logs")
async def get_weekly_logs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's weekly logs."""
    logs = db.query(WeeklyLog).filter(WeeklyLog.user_id == current_user.id).order_by(WeeklyLog.week_start_date.desc()).all()

    return [{
        "id": log.id,
        "week_start_date": log.week_start_date,
        "schedule_type": log.schedule_type,
        "daily_hours": json.loads(log.daily_hours) if log.daily_hours else [],
        "rolling_totals": json.loads(log.rolling_totals) if log.rolling_totals else [],
        "max_rolling_total": log.max_rolling_total,
        "compliance_status": log.compliance_status,
        "created_at": log.created_at.isoformat()
    } for log in logs]

# HOS reference endpoints (no auth required)
@app.get("/api/hos/reference")
async def get_hos_reference():
    return {
        "daily_driving_limit": {
            "title": "Daily Driving Limit",
            "content": "No driver may drive more than 11 hours following 10 consecutive hours off duty.",
            "limit": 11
        },
        "daily_window_limit": {
            "title": "14-Hour Window",
            "content": "A driver may not drive after being on duty for 14 hours following 10 consecutive hours off duty.",
            "limit": 14
        },
        "break_requirement": {
            "title": "30-Minute Break",
            "content": "Drivers must take a 30-minute break after 8 hours of driving.",
            "driving_threshold": 8,
            "break_duration": 0.5
        },
        "weekly_limits": {
            "title": "Weekly Limits",
            "content": "60 hours on-duty in 7 consecutive days, or 70 hours on-duty in 8 consecutive days.",
            "options": ["60h_7d", "70h_8d"]
        }
    }

@app.get("/api/hos/exceptions")
async def get_hos_exceptions():
    return {
        "sleeper_berth": {
            "title": "Sleeper Berth Exception",
            "content": "Up to 2 hours of sleeper berth time can be used to extend the 14-hour window.",
            "max_extension": 2
        },
        "adverse_conditions": {
            "title": "Adverse Driving Conditions",
            "content": "Daily driving limit may be extended by 2 hours under adverse conditions.",
            "extension": 2
        },
        "oilfield_operations": {
            "title": "Oilfield Operations",
            "content": "Special rules apply for oilfield operations with 24-hour restart.",
            "restart_hours": 24
        }
    }
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c * 0.621371


def estimate_route(start: str, end: str):
    start_coords = parse_coordinates(start)
    end_coords = parse_coordinates(end)
    if start_coords is None or end_coords is None:
        raise ValueError("Invalid coordinate format for route estimation")

    lat1, lon1 = start_coords[1], start_coords[0]
    lat2, lon2 = end_coords[1], end_coords[0]
    distance_miles = haversine_distance(lat1, lon1, lat2, lon2)
    duration_hours = distance_miles / 55.0

    return {
        "distance": round(distance_miles, 2),
        "duration": round(duration_hours, 2),
        "route": [
            [start_coords[0], start_coords[1]],
            [end_coords[0], end_coords[1]]
        ]
    }

class TripRequest(BaseModel):
    current_location: str  # "lat,lng" or address
    pickup_location: str   # "lat,lng" or address
    dropoff_location: str  # "lat,lng" or address
    cycle_used: float      # hours already used in current cycle
    schedule_type: str = "70h_8d"  # "60h_7d" or "70h_8d"

class RouteResponse(BaseModel):
    distance: float  # miles
    duration: float  # hours
    route: List[Dict[str, Any]]

class DailyLimitsRequest(BaseModel):
    shift_start: str  # ISO datetime string
    shift_end: str    # ISO datetime string
    driving_hours: float
    break_hours: float = 0

class WeeklyLimitsRequest(BaseModel):
    schedule_type: str  # "60h_7d" or "70h_8d"
    daily_hours: List[float]  # List of on-duty hours for each day

class HosReference(BaseModel):
    title: str
    content: str
    category: str

@app.post("/api/trip/plan")
async def plan_trip(trip: TripRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Plan a complete trip with HOS compliance"""
    try:
        # Resolve locations (address to coordinates)
        current_loc = resolve_location(trip.current_location)
        pickup_loc = resolve_location(trip.pickup_location)
        dropoff_loc = resolve_location(trip.dropoff_location)
        
        # Get routes
        pickup_route = await get_route(current_loc, pickup_loc)
        delivery_route = await get_route(pickup_loc, dropoff_loc)

        total_distance = pickup_route["distance"] + delivery_route["distance"]
        total_drive_time = pickup_route["duration"] + delivery_route["duration"]

        # Add business assumptions
        total_time = total_drive_time + PICKUP_TIME + DROPOFF_TIME

        # Calculate fuel stops
        fuel_stops = max(0, int(total_distance // FUEL_INTERVAL))

        # HOS planning logic
        timeline = []
        current_time = datetime.now()
        driving_today = trip.cycle_used
        day_start = current_time
        weekly_limit = WEEKLY_70_8_LIMIT if trip.schedule_type == "70h_8d" else WEEKLY_60_7_LIMIT
        days_limit = 8 if trip.schedule_type == "70h_8d" else 7

        # Start with pickup
        timeline.append({
            "type": "driving",
            "description": "Drive to pickup",
            "start": current_time.isoformat(),
            "duration": pickup_route["duration"],
            "distance": pickup_route["distance"]
        })
        current_time += timedelta(hours=pickup_route["duration"])
        driving_today += pickup_route["duration"]

        # Pickup time
        timeline.append({
            "type": "on_duty",
            "description": "Pickup operations",
            "start": current_time.isoformat(),
            "duration": PICKUP_TIME,
            "distance": 0
        })
        current_time += timedelta(hours=PICKUP_TIME)

        # Drive to delivery
        timeline.append({
            "type": "driving",
            "description": "Drive to delivery",
            "start": current_time.isoformat(),
            "duration": delivery_route["duration"],
            "distance": delivery_route["distance"]
        })
        current_time += timedelta(hours=delivery_route["duration"])
        driving_today += delivery_route["duration"]

        # Check HOS compliance and add breaks/rests
        if driving_today >= BREAK_REQUIREMENT:
            timeline.append({
                "type": "off_duty",
                "description": "30-minute break",
                "start": current_time.isoformat(),
                "duration": BREAK_DURATION,
                "distance": 0
            })
            current_time += timedelta(hours=BREAK_DURATION)

        # Delivery time
        timeline.append({
            "type": "on_duty",
            "description": "Delivery operations",
            "start": current_time.isoformat(),
            "duration": DROPOFF_TIME,
            "distance": 0
        })
        current_time += timedelta(hours=DROPOFF_TIME)

        # Add fuel stops if needed
        if fuel_stops > 0:
            fuel_stop_time = 0.5  # 30 minutes per fuel stop
            timeline.append({
                "type": "on_duty",
                "description": f"Fuel stop ({fuel_stops} stops)",
                "start": current_time.isoformat(),
                "duration": fuel_stops * fuel_stop_time,
                "distance": 0
            })
            current_time += timedelta(hours=fuel_stops * fuel_stop_time)

        return {
            "total_distance": round(total_distance, 2),
            "total_drive_time": round(total_drive_time, 2),
            "total_time": round(total_time, 2),
            "fuel_stops": fuel_stops,
            "timeline": timeline,
            "estimated_completion": current_time.isoformat(),
            "hos_compliant": driving_today <= DAILY_DRIVING_LIMIT
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trip planning error: {str(e)}")

@app.get("/api/hos/daily-limits")
async def calculate_daily_limits(
    shift_start: str,
    shift_end: str,
    driving_hours: float,
    break_hours: float = 0
):
    try:
        start_dt = datetime.fromisoformat(shift_start.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(shift_end.replace('Z', '+00:00'))

        if end_dt <= start_dt:
            raise HTTPException(status_code=400, detail="Shift end must be after start")

        total_shift_hours = (end_dt - start_dt).total_seconds() / 3600

        # Calculate remaining driving hours
        remaining_driving = max(0, DAILY_DRIVING_LIMIT - driving_hours)

        # Calculate remaining window time
        remaining_window = max(0, DAILY_WINDOW_LIMIT - total_shift_hours)

        # Check break compliance
        break_required = driving_hours >= BREAK_REQUIREMENT
        break_compliant = not break_required or break_hours >= BREAK_DURATION

        # Compliance status
        if remaining_driving > 0 and remaining_window > 0 and break_compliant:
            status = "compliant"
        elif remaining_driving <= 0 or remaining_window <= 0:
            status = "violation"
        else:
            status = "warning"

        return {
            "remaining_driving_hours": remaining_driving,
            "remaining_window_hours": remaining_window,
            "break_required": break_required,
            "break_compliant": break_compliant,
            "total_shift_hours": total_shift_hours,
            "compliance_status": status
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")

@app.get("/api/hos/weekly-limits")
async def calculate_weekly_limits(schedule_type: str, daily_hours: str):
    try:
        # Parse comma-separated daily hours
        hours_list = [float(h.strip()) for h in daily_hours.split(',') if h.strip()]

        if schedule_type == "60h_7d":
            limit = 60
            days = 7
        elif schedule_type == "70h_8d":
            limit = 70
            days = 8
        else:
            raise HTTPException(status_code=400, detail="Invalid schedule type")

        if len(hours_list) != days:
            raise HTTPException(status_code=400, detail=f"Expected {days} days, got {len(hours_list)}")

        # Calculate rolling totals (last 7 or 8 days)
        rolling_totals = []
        for i in range(len(hours_list)):
            start_idx = max(0, i - (days - 1))
            rolling_total = sum(hours_list[start_idx:i+1])
            rolling_totals.append(rolling_total)

        # Check compliance
        violations = [i for i, total in enumerate(rolling_totals) if total > limit]
        warnings = [i for i, total in enumerate(rolling_totals) if total > limit * 0.9 and total <= limit]

        return {
            "schedule_type": schedule_type,
            "weekly_limit": limit,
            "daily_hours": hours_list,
            "rolling_totals": rolling_totals,
            "violations": violations,
            "warnings": warnings,
            "max_rolling_total": max(rolling_totals),
            "compliance_status": "violation" if violations else "warning" if warnings else "compliant"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid hours format: {str(e)}")

@app.get("/api/hos/reference")
async def get_hos_reference():
    return {
        "daily_driving_limit": {
            "title": "Daily Driving Limit",
            "content": "No driver may drive more than 11 hours following 10 consecutive hours off duty.",
            "limit": 11
        },
        "daily_window_limit": {
            "title": "14-Hour Window",
            "content": "A driver may not drive after being on duty for 14 hours following 10 consecutive hours off duty.",
            "limit": 14
        },
        "break_requirement": {
            "title": "30-Minute Break",
            "content": "Drivers must take a 30-minute break after 8 hours of driving.",
            "driving_threshold": 8,
            "break_duration": 0.5
        },
        "weekly_limits": {
            "title": "Weekly Limits",
            "content": "60 hours on-duty in 7 consecutive days, or 70 hours on-duty in 8 consecutive days.",
            "options": ["60h_7d", "70h_8d"]
        }
    }

@app.get("/api/hos/exceptions")
async def get_hos_exceptions():
    return {
        "sleeper_berth": {
            "title": "Sleeper Berth Exception",
            "content": "Up to 2 hours of sleeper berth time can be used to extend the 14-hour window.",
            "max_extension": 2
        },
        "adverse_conditions": {
            "title": "Adverse Driving Conditions",
            "content": "Daily driving limit may be extended by 2 hours under adverse conditions.",
            "extension": 2
        },
        "oilfield_operations": {
            "title": "Oilfield Operations",
            "content": "Special rules apply for oilfield operations with 24-hour restart.",
            "restart_hours": 24
        }
    }
