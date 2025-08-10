"""
URL configuration for BitEx project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    # Admin interface
    path('admin/', admin.site.urls),
    
    # Main dashboard (redirect root to dashboard)
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    
    # App URLs
    path('dashboard/', include('apps.dashboard.urls')),
    path('market/', include('apps.market.urls')),
    path('analysis/', include('apps.analysis.urls')),
    path('trading/', include('apps.trading.urls')),
    path('notifications/', include('apps.notifications.urls')),
    
    # API URLs
    path('api/', include('config.api_urls')),
    
    # Authentication URLs
    path('accounts/', include('django.contrib.auth.urls')),
]

# Static and media files serving in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Add Django Debug Toolbar if installed
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns

# Custom admin site headers
admin.site.site_header = 'BitEx 智能交易助手'
admin.site.site_title = 'BitEx Admin'
admin.site.index_title = '管理后台'