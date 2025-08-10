"""
URL configuration for dashboard app.
"""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Main dashboard
    path('', views.dashboard_home, name='home'),
    
    # Alerts
    path('alerts/', views.alerts_list, name='alerts'),
    
    # Decisions
    path('decisions/', views.decisions_list, name='decisions'),
    path('decisions/<uuid:decision_id>/', views.decision_detail, name='decision_detail'),
    path('decisions/<uuid:decision_id>/confirm/', views.confirm_decision, name='confirm_decision'),
    
    # Settings
    path('settings/', views.settings_view, name='settings'),
    
    # API endpoints
    path('api/market-data/', views.market_data_api, name='market_data_api'),
]