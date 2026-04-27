from rest_framework import serializers
from .models import User, TripHistory, DailyLog, WeeklyLog
from django.contrib.auth import get_user_model

User = get_user_model()

class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'full_name', 'dob', 'license_number', 'company_name', 'location')

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            **{k: v for k, v in validated_data.items() if k != 'password'}
        )
        return user

class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

class UserResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'full_name', 'dob', 'license_number', 'company_name', 'location', 'created_at')

class TripRequestSerializer(serializers.Serializer):
    current_location = serializers.CharField()
    pickup_location = serializers.CharField()
    dropoff_location = serializers.CharField()
    cycle_used = serializers.FloatField(default=0)
    schedule_type = serializers.CharField(default='70h_8d')

class DailyLogRequestSerializer(serializers.Serializer):
    date = serializers.CharField()
    shift_start = serializers.CharField()
    shift_end = serializers.CharField()
    driving_hours = serializers.FloatField()
    break_hours = serializers.FloatField(default=0)
    location = serializers.CharField(required=False)
    time_zone = serializers.CharField(default='Asia/Kolkata')

class WeeklyLogRequestSerializer(serializers.Serializer):
    week_start_date = serializers.CharField()
    schedule_type = serializers.CharField(default='70h_8d')
    daily_hours = serializers.ListField(child=serializers.FloatField())

class TripHistorySerializer(serializers.ModelSerializer):
    timeline = serializers.SerializerMethodField()
    estimated_completion = serializers.DateTimeField(source='estimated_completion.isoformat() if estimated_completion else None')
    created_at = serializers.DateTimeField(source='created_at.isoformat()')

    class Meta:
        model = TripHistory
        fields = '__all__'

    def get_timeline(self, obj):
        import json
        return json.loads(obj.timeline) if obj.timeline else []

class DailyLogSerializer(serializers.ModelSerializer):
    shift_start = serializers.DateTimeField(source='shift_start.isoformat()')
    shift_end = serializers.DateTimeField(source='shift_end.isoformat()')
    created_at = serializers.DateTimeField(source='created_at.isoformat()')

    class Meta:
        model = DailyLog
        fields = '__all__'

class WeeklyLogSerializer(serializers.ModelSerializer):
    daily_hours = serializers.SerializerMethodField()
    rolling_totals = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source='created_at.isoformat()')

    class Meta:
        model = WeeklyLog
        fields = '__all__'

    def get_daily_hours(self, obj):
        import json
        return json.loads(obj.daily_hours) if obj.daily_hours else []

    def get_rolling_totals(self, obj):
        import json
        return json.loads(obj.rolling_totals) if obj.rolling_totals else []

