from django.db import models
from django.contrib.auth.models import AbstractUser
import json
from datetime import datetime

class User(AbstractUser):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True, null=True)
    dob = models.CharField(max_length=20, blank=True, null=True)
    license_number = models.CharField(max_length=50, blank=True, null=True)
    company_name = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

class TripHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    current_location = models.CharField(max_length=255)
    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)
    total_distance = models.FloatField()
    total_drive_time = models.FloatField()
    total_time = models.FloatField()
    fuel_stops = models.IntegerField(default=0)
    cycle_used = models.FloatField(default=0)
    schedule_type = models.CharField(max_length=20, default='70h_8d')
    timeline = models.TextField(blank=True, null=True)  # JSON
    estimated_completion = models.DateTimeField(blank=True, null=True)
    hos_compliant = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

class DailyLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.CharField(max_length=10)  # YYYY-MM-DD
    shift_start = models.DateTimeField()
    shift_end = models.DateTimeField()
    driving_hours = models.FloatField(default=0)
    break_hours = models.FloatField(default=0)
    location = models.CharField(max_length=255, blank=True, null=True)
    time_zone = models.CharField(max_length=50, default='Asia/Kolkata')
    compliance_status = models.CharField(max_length=20, default='compliant')
    created_at = models.DateTimeField(auto_now_add=True)

class WeeklyLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    week_start_date = models.CharField(max_length=10)  # YYYY-MM-DD
    schedule_type = models.CharField(max_length=20, default='70h_8d')
    daily_hours = models.TextField(blank=True, null=True)  # JSON
    rolling_totals = models.TextField(blank=True, null=True)  # JSON
    max_rolling_total = models.FloatField(default=0)
    compliance_status = models.CharField(max_length=20, default='compliant')
    created_at = models.DateTimeField(auto_now_add=True)

