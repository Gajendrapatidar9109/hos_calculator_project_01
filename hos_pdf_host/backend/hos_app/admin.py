from django.contrib import admin
from .models import User, TripHistory, DailyLog, WeeklyLog

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'created_at')
    search_fields = ('username', 'email')

@admin.register(TripHistory)
class TripHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'hos_compliant', 'created_at')
    list_filter = ('hos_compliant', 'schedule_type')

@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'compliance_status')
    list_filter = ('compliance_status',)

@admin.register(WeeklyLog)
class WeeklyLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'week_start_date', 'compliance_status')
    list_filter = ('compliance_status',)

