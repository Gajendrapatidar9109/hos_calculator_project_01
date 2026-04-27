# HOS Calculator & Tracker

A comprehensive Hours of Service (HOS) calculator and tracker app based on FMCSA regulations (49 CFR Part 395). Built with FastAPI backend and React frontend.

## Features

### Trip Planner Tab (NEW)
- Input current location, pickup, and dropoff coordinates
- Automatic route calculation using OpenRouteService API
- Intelligent trip planning with HOS compliance
- Automatic ELD log generation with duty status tracking
- Multi-day trip support with fuel stops and rest periods
- Business assumptions: 1-hour pickup/dropoff, fuel every 1000 miles

### Daily Limits Tab
- Enter shift start/end times, driving hours, and break time
- Calculates remaining driving hours (11-hour limit)
- Shows remaining window time (14-hour limit)
- Checks 30-minute break requirement compliance
- Color-coded progress bars and compliance status alerts

### Weekly Limits Tab
- Choose between 70-hour/8-day or 60-hour/7-day schedules
- Enter on-duty hours for each day
- Tracks rolling totals against weekly limits
- Warnings when approaching or exceeding limits

### Quick Reference Tab
- Core HOS rules and exceptions overview
- Interactive buttons for detailed sleeper berth rules
- Exception mode toggles

## Project Structure

- `backend/` - FastAPI backend providing HOS calculations, route planning, and ELD log generation
- `frontend/` - React + Vite frontend with tabbed interface and map integration
- `backend/hos_data/` - HOS rules and reference data

## Setup

### Backend
```bash
cd backend
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open the frontend URL (usually `http://localhost:5173`) in your browser.

## API Endpoints

- `POST /api/trip/plan` - Plan complete trip with HOS compliance and ELD logs
- `GET /api/route` - Get route information between two points
- `GET /api/hos/daily-limits` - Calculate daily limits
- `GET /api/hos/weekly-limits` - Calculate weekly limits
- `GET /api/hos/reference` - Get HOS rules reference
- `GET /api/hos/exceptions` - Get exception details

## Key Features Implemented

✅ **Trip-Based Input System** - Current location, pickup, dropoff, cycle used
✅ **Route + Map Integration** - OpenRouteService API for distance/duration
✅ **Intelligent Trip Planning** - Automatic HOS compliance with breaks/rest
✅ **ELD Log Generation** - Daily log sheets with duty status (Off Duty, Sleeper, Driving, On Duty)
✅ **Multi-Day Support** - Handles trips spanning multiple days
✅ **Business Assumptions** - Fuel stops, pickup/dropoff times
✅ **Table Format Output** - ELD logs displayed in proper table format
✅ **Location & Time Zone** - Support for different locations and time zones
# hos_calculator_project
