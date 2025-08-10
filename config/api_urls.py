"""
API URL configuration for BitEx project.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token

# Create a router and register our viewsets with it
router = DefaultRouter()

# The API URLs are now determined automatically by the router
urlpatterns = [
    # Authentication
    path('auth/token/', obtain_auth_token, name='api_token_auth'),
    
    # Include the router URLs
    path('', include(router.urls)),
    
    # App-specific API URLs
    path('market/', include('apps.market.api_urls')),
    path('analysis/', include('apps.analysis.api_urls')),
    path('trading/', include('apps.trading.api_urls')),
    path('notifications/', include('apps.notifications.api_urls')),
    
    # REST Framework browsable API (development only)
    path('auth/', include('rest_framework.urls')),
]