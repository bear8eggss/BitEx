"""
Django admin configuration for core models.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    UserProfile, TradingSymbol, MarketAlert, 
    DecisionRecord, SystemConfiguration, ActivityLog
)


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = '用户配置'


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(TradingSymbol)
class TradingSymbolAdmin(admin.ModelAdmin):
    list_display = ['symbol', 'base_asset', 'quote_asset', 'is_active', 'created_at']
    list_filter = ['is_active', 'base_asset', 'quote_asset']
    search_fields = ['symbol', 'base_asset', 'quote_asset']
    ordering = ['symbol']


@admin.register(MarketAlert)
class MarketAlertAdmin(admin.ModelAdmin):
    list_display = ['symbol', 'alert_type', 'user', 'status', 'confidence_score', 'created_at']
    list_filter = ['alert_type', 'status', 'symbol__symbol']
    search_fields = ['user__username', 'symbol__symbol', 'trigger_condition']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'symbol')


@admin.register(DecisionRecord)
class DecisionRecordAdmin(admin.ModelAdmin):
    list_display = ['alert_symbol', 'user', 'status', 'user_action', 'created_at', 'expires_at']
    list_filter = ['status', 'user_action', 'alert__alert_type']
    search_fields = ['user__username', 'alert__symbol__symbol', 'user_notes']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at', 'market_data', 'llm_advice']
    
    def alert_symbol(self, obj):
        return obj.alert.symbol.symbol
    alert_symbol.short_description = '交易对'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'user', 'alert__symbol'
        )


@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = ['config_type', 'key', 'is_active', 'updated_at']
    list_filter = ['config_type', 'is_active']
    search_fields = ['key', 'description']
    ordering = ['config_type', 'key']
    
    fieldsets = (
        (None, {
            'fields': ('config_type', 'key', 'description', 'is_active')
        }),
        ('配置值', {
            'fields': ('value',),
            'classes': ('wide',),
        }),
    )


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['level', 'category', 'action', 'user', 'created_at']
    list_filter = ['level', 'category', 'created_at']
    search_fields = ['action', 'description', 'user__username']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')