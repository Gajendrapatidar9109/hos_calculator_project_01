import math
import requests
import os
import json
from datetime import datetime, timedelta
from django.conf import settings

# HOS Constants
DAILY_DRIVING_LIMIT = 11
DAILY_WINDOW_LIMIT = 14
BREAK_REQUIREMENT = 8
BREAK_DURATION = 0.5
WEEKLY_70_8_LIMIT = 70
WEEKLY_60_7_LIMIT = 60
FUEL_INTERVAL = 1000
PICKUP_TIME = 1
DROPOFF_TIME = 1

OPENROUTESERVICE_API_KEY = getattr(settings, 'OPENROUTESERVICE_API_KEY', os.getenv("OPENROUTESERVICE_API_KEY"))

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

def resolve_location(loc: str) -> str:
    loc_lower = loc.lower().strip()
    if loc_lower in CITY_COORDINATES:
        return CITY_COORDINATES[loc_lower]
    if ',' in loc:
        return loc
    for city, coords in CITY_COORDINATES.items():
        if city in loc_lower or loc_lower in city:
            return coords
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
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c * 0.621371

def estimate_route(start: str, end: str):
    start_coords = parse_coordinates(start)
    end_coords = parse_coordinates(end)
    if start_coords is None or end_coords is None:
        raise ValueError("Invalid coordinate format")
    lat1, lon1 = start_coords[1], start_coords[0]
    lat2, lon2 = end_coords[1], end_coords[0]
    distance_miles = haversine_distance(lat1, lon1, lat2, lon2)
    duration_hours = distance_miles / 55.0
    return {
        "distance": round(distance_miles, 2),
        "duration": round(duration_hours, 2),
        "route": [[start_coords[0], start_coords[1]], [end_coords[0], end_coords[1]]]
    }

def get_route(start: str, end: str):
    start = resolve_location(start)
    end = resolve_location(end)
    if OPENROUTESERVICE_API_KEY:
        url = "https://api.openrouteservice.org/v2/directions/driving-car"
        params = {"start": start, "end": end}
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
    return estimate_route(start, end)

def get_password_hash(password: str):
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str):
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
    return pwd_context.verify(plain_password, hashed_password)

