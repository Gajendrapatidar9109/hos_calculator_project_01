from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('auth/register', views.RegisterView.as_view(), name='register'),
    path('auth/login', views.LoginView.as_view(), name='login'),
    path('auth/me', views.UserProfileView.as_view(), name='user_profile'),
    
    # Trip
    path('trip/plan', views.PlanTripView.as_view(), name='plan_trip'),
    path('trip/history', views.TripHistoryView.as_view(), name='trip_history'),
    
    # Daily logs
    path('daily/log', views.SaveDailyLogView.as_view(), name='save_daily_log'),
    path('daily/logs', views.DailyLogsView.as_view(), name='daily_logs'),
    
    # Weekly logs
    path('weekly/log', views.SaveWeeklyLogView.as_view(), name='save_weekly_log'),
    path('weekly/logs', views.WeeklyLogsView.as_view(), name='weekly_logs'),
    
    # HOS reference (no auth)
    path('hos/reference', views.HOSReferenceView.as_view(), name='hos_reference'),
    path('hos/exceptions', views.HOSExceptionsView.as_view(), name='hos_exceptions'),
    path('hos/daily-limits', views.DailyLimitsView.as_view(), name='daily_limits'),
    path('hos/weekly-limits', views.WeeklyLimitsView.as_view(), name='weekly_limits'),
    
    # Route
    path('route', views.RouteView.as_view(), name='route'),
]

