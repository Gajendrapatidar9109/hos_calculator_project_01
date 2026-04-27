from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
import json
from datetime import datetime, timedelta

from .models import User, TripHistory, DailyLog, WeeklyLog
from .serializers import (
    UserCreateSerializer, UserLoginSerializer, UserResponseSerializer,
    TripRequestSerializer, DailyLogRequestSerializer, WeeklyLogRequestSerializer,
    TripHistorySerializer, DailyLogSerializer, WeeklyLogSerializer
)
from .utils import (
    DAILY_DRIVING_LIMIT, DAILY_WINDOW_LIMIT, BREAK_REQUIREMENT, BREAK_DURATION,
    WEEKLY_70_8_LIMIT, WEEKLY_60_7_LIMIT, FUEL_INTERVAL, PICKUP_TIME, DROPOFF_TIME,
    resolve_location, get_route, get_password_hash, verify_password
)

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'User registered successfully'}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']
            user = authenticate(username=username, password=password)
            if user:
                refresh = RefreshToken.for_user(user)
                return Response({
                    'access_token': str(refresh.access_token),
                    'token_type': 'bearer'
                })
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserResponseSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        user = request.user
        serializer = UserCreateSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            password = serializer.validated_data.pop('password', None)
            if password:
                user.set_password(password)
            serializer.save()
            return Response({'message': 'Profile updated successfully'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class RouteView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        if not start or not end:
            return Response({'error': 'start and end required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            route = get_route(start, end)
            return Response(route)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PlanTripView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TripRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        trip = serializer.validated_data
        try:
            current_loc = resolve_location(trip['current_location'])
            pickup_loc = resolve_location(trip['pickup_location'])
            dropoff_loc = resolve_location(trip['dropoff_location'])

            pickup_route = get_route(current_loc, pickup_loc)
            delivery_route = get_route(pickup_loc, dropoff_loc)

            total_distance = pickup_route["distance"] + delivery_route["distance"]
            total_drive_time = pickup_route["duration"] + delivery_route["duration"]
            total_time = total_drive_time + PICKUP_TIME + DROPOFF_TIME
            fuel_stops = max(0, int(total_distance // FUEL_INTERVAL))

            timeline = []
            current_time = timezone.now()
            driving_today = trip['cycle_used']

            # Build timeline (same logic as FastAPI)
            timeline.append({
                "type": "driving", "description": "Drive to pickup",
                "start": current_time.isoformat(), "duration": pickup_route["duration"], "distance": pickup_route["distance"]
            })
            current_time += timedelta(hours=pickup_route["duration"])
            driving_today += pickup_route["duration"]

            timeline.append({
                "type": "on_duty", "description": "Pickup operations",
                "start": current_time.isoformat(), "duration": PICKUP_TIME, "distance": 0
            })
            current_time += timedelta(hours=PICKUP_TIME)

            timeline.append({
                "type": "driving", "description": "Drive to delivery",
                "start": current_time.isoformat(), "duration": delivery_route["duration"], "distance": delivery_route["distance"]
            })
            current_time += timedelta(hours=delivery_route["duration"])
            driving_today += delivery_route["duration"]

            if driving_today >= BREAK_REQUIREMENT:
                timeline.append({
                    "type": "off_duty", "description": "30-minute break",
                    "start": current_time.isoformat(), "duration": BREAK_DURATION, "distance": 0
                })
                current_time += timedelta(hours=BREAK_DURATION)

            timeline.append({
                "type": "on_duty", "description": "Delivery operations",
                "start": current_time.isoformat(), "duration": DROPOFF_TIME, "distance": 0
            })
            current_time += timedelta(hours=DROPOFF_TIME)

            if fuel_stops > 0:
                fuel_stop_time = 0.5 * fuel_stops
                timeline.append({
                    "type": "on_duty", "description": f"Fuel stop ({fuel_stops} stops)",
                    "start": current_time.isoformat(), "duration": fuel_stop_time, "distance": 0
                })
                current_time += timedelta(hours=fuel_stop_time)

            # Save
            trip_record = TripHistory.objects.create(
                user=request.user,
                current_location=trip['current_location'],
                pickup_location=trip['pickup_location'],
                dropoff_location=trip['dropoff_location'],
                total_distance=total_distance,
                total_drive_time=total_drive_time,
                total_time=total_time,
                fuel_stops=fuel_stops,
                cycle_used=trip['cycle_used'],
                schedule_type=trip['schedule_type'],
                timeline=json.dumps(timeline),
                estimated_completion=current_time,
                hos_compliant=driving_today <= DAILY_DRIVING_LIMIT
            )

            return Response({
                "total_distance": round(total_distance, 2),
                "total_drive_time": round(total_drive_time, 2),
                "total_time": round(total_time, 2),
                "fuel_stops": fuel_stops,
                "timeline": timeline,
                "estimated_completion": current_time.isoformat(),
                "hos_compliant": driving_today <= DAILY_DRIVING_LIMIT,
                "trip_id": trip_record.id
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class TripHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        trips = TripHistory.objects.filter(user=request.user).order_by('-created_at')
        serializer = TripHistorySerializer(trips, many=True)
        return Response(serializer.data)

class SaveDailyLogView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DailyLogRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            start_dt = datetime.fromisoformat(data['shift_start'].replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(data['shift_end'].replace('Z', '+00:00'))

            if end_dt <= start_dt:
                return Response({'error': 'Shift end must be after start'}, status=status.HTTP_400_BAD_REQUEST)

            total_shift_hours = (end_dt - start_dt).total_seconds() / 3600
            remaining_driving = max(0, DAILY_DRIVING_LIMIT - data['driving_hours'])
            remaining_window = max(0, DAILY_WINDOW_LIMIT - total_shift_hours)
            break_required = data['driving_hours'] >= BREAK_REQUIREMENT
            break_compliant = not break_required or data['break_hours'] >= BREAK_DURATION

            status_val = "compliant"
            if remaining_driving <= 0 or remaining_window <= 0:
                status_val = "violation"
            elif not break_compliant:
                status_val = "warning"

            log = DailyLog.objects.create(
                user=request.user,
                date=data['date'],
                shift_start=start_dt,
                shift_end=end_dt,
                driving_hours=data['driving_hours'],
                break_hours=data['break_hours'],
                location=data.get('location'),
                time_zone=data['time_zone'],
                compliance_status=status_val
            )

            return Response({
                "id": log.id,
                "remaining_driving_hours": remaining_driving,
                "remaining_window_hours": remaining_window,
                "break_required": break_required,
                "break_compliant": break_compliant,
                "total_shift_hours": total_shift_hours,
                "compliance_status": status_val
            })
        except ValueError as e:
            return Response({'error': f'Invalid datetime: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

class DailyLogsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        logs = DailyLog.objects.filter(user=request.user).order_by('-date')
        serializer = DailyLogSerializer(logs, many=True)
        return Response(serializer.data)

class SaveWeeklyLogView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = WeeklyLogRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        if data['schedule_type'] == "60h_7d":
            limit, days = 60, 7
        elif data['schedule_type'] == "70h_8d":
            limit, days = 70, 8
        else:
            return Response({'error': 'Invalid schedule type'}, status=status.HTTP_400_BAD_REQUEST)

        if len(data['daily_hours']) != days:
            return Response({'error': f'Expected {days} days'}, status=status.HTTP_400_BAD_REQUEST)

        rolling_totals = []
        for i in range(len(data['daily_hours'])):
            start_idx = max(0, i - (days - 1))
            rolling_total = sum(data['daily_hours'][start_idx:i+1])
            rolling_totals.append(rolling_total)

        violations = [i for i, total in enumerate(rolling_totals) if total > limit]
        warnings = [i for i, total in enumerate(rolling_totals) if total > limit * 0.9 and total <= limit]
        compliance_status = "violation" if violations else "warning" if warnings else "compliant"

        log = WeeklyLog.objects.create(
            user=request.user,
            week_start_date=data['week_start_date'],
            schedule_type=data['schedule_type'],
            daily_hours=json.dumps(data['daily_hours']),
            rolling_totals=json.dumps(rolling_totals),
            max_rolling_total=max(rolling_totals),
            compliance_status=compliance_status
        )

        return Response({
            "id": log.id,
            "schedule_type": data['schedule_type'],
            "weekly_limit": limit,
            "daily_hours": data['daily_hours'],
            "rolling_totals": rolling_totals,
            "violations": violations,
            "warnings": warnings,
            "max_rolling_total": max(rolling_totals),
            "compliance_status": compliance_status
        })

class WeeklyLogsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        logs = WeeklyLog.objects.filter(user=request.user).order_by('-week_start_date')
        serializer = WeeklyLogSerializer(logs, many=True)
        return Response(serializer.data)

class DailyLimitsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        shift_start = request.query_params.get('shift_start')
        shift_end = request.query_params.get('shift_end')
        driving_hours = float(request.query_params.get('driving_hours', 0))
        break_hours = float(request.query_params.get('break_hours', 0))

        try:
            start_dt = datetime.fromisoformat(shift_start.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(shift_end.replace('Z', '+00:00'))
            if end_dt <= start_dt:
                return Response({'error': 'Shift end must be after start'}, status=status.HTTP_400_BAD_REQUEST)

            total_shift_hours = (end_dt - start_dt).total_seconds() / 3600
            remaining_driving = max(0, DAILY_DRIVING_LIMIT - driving_hours)
            remaining_window = max(0, DAILY_WINDOW_LIMIT - total_shift_hours)
            break_required = driving_hours >= BREAK_REQUIREMENT
            break_compliant = not break_required or break_hours >= BREAK_DURATION

            status_val = "compliant"
            if remaining_driving <= 0 or remaining_window <= 0:
                status_val = "violation"
            elif not break_compliant:
                status_val = "warning"

            return Response({
                "remaining_driving_hours": remaining_driving,
                "remaining_window_hours": remaining_window,
                "break_required": break_required,
                "break_compliant": break_compliant,
                "total_shift_hours": total_shift_hours,
                "compliance_status": status_val
            })
        except ValueError as e:
            return Response({'error': f'Invalid datetime: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

class WeeklyLimitsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        schedule_type = request.query_params.get('schedule_type', '70h_8d')
        daily_hours_str = request.query_params.get('daily_hours', '')

        try:
            hours_list = [float(h.strip()) for h in daily_hours_str.split(',') if h.strip()]

            if schedule_type == "60h_7d":
                limit, days = 60, 7
            elif schedule_type == "70h_8d":
                limit, days = 70, 8
            else:
                return Response({'error': 'Invalid schedule type'}, status=status.HTTP_400_BAD_REQUEST)

            if len(hours_list) != days:
                return Response({'error': f'Expected {days} days'}, status=status.HTTP_400_BAD_REQUEST)

            rolling_totals = []
            for i in range(len(hours_list)):
                start_idx = max(0, i - (days - 1))
                rolling_total = sum(hours_list[start_idx:i+1])
                rolling_totals.append(rolling_total)

            violations = [i for i, total in enumerate(rolling_totals) if total > limit]
            warnings = [i for i, total in enumerate(rolling_totals) if total > limit * 0.9 and total <= limit]

            return Response({
                "schedule_type": schedule_type,
                "weekly_limit": limit,
                "daily_hours": hours_list,
                "rolling_totals": rolling_totals,
                "violations": violations,
                "warnings": warnings,
                "max_rolling_total": max(rolling_totals),
                "compliance_status": "violation" if violations else "warning" if warnings else "compliant"
            })
        except ValueError as e:
            return Response({'error': f'Invalid hours: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

class HOSReferenceView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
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
        })

class HOSExceptionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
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
        })

