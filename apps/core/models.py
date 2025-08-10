"""
Core models for BitEx application.
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class TimeStampedModel(models.Model):
    """
    Abstract base class that provides created_at and updated_at fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


class UserProfile(TimeStampedModel):
    """
    Extended user profile with trading preferences.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    timezone = models.CharField(max_length=50, default='Asia/Shanghai')
    risk_tolerance = models.CharField(
        max_length=10,
        choices=[
            ('low', '低风险'),
            ('medium', '中等风险'),
            ('high', '高风险'),
        ],
        default='medium'
    )
    default_position_size = models.DecimalField(max_digits=5, decimal_places=2, default=2.0)
    email_notifications = models.BooleanField(default=True)
    web_notifications = models.BooleanField(default=True)
    wechat_notifications = models.BooleanField(default=False)
    wechat_user_id = models.CharField(max_length=100, blank=True)
    
    def __str__(self):
        return f"{self.user.username} Profile"


class TradingSymbol(TimeStampedModel):
    """
    Supported trading symbols configuration.
    """
    symbol = models.CharField(max_length=20, unique=True)
    base_asset = models.CharField(max_length=10)
    quote_asset = models.CharField(max_length=10)
    is_active = models.BooleanField(default=True)
    min_notional = models.DecimalField(max_digits=20, decimal_places=8, default=10.0)
    tick_size = models.DecimalField(max_digits=20, decimal_places=8, default=0.01)
    
    class Meta:
        verbose_name = '交易对'
        verbose_name_plural = '交易对'
        
    def __str__(self):
        return self.symbol


class MarketAlert(TimeStampedModel):
    """
    Market alert configuration and history.
    """
    ALERT_TYPES = [
        ('BREAKOUT', '突破'),
        ('SUPPORT_BREAK', '支撑破位'),
        ('RSI_DIVERGENCE', 'RSI背离'),
        ('VOLUME_SPIKE', '成交量异常'),
        ('PRICE_CHANGE', '价格变动'),
    ]
    
    ALERT_STATUS = [
        ('pending', '待处理'),
        ('triggered', '已触发'),
        ('expired', '已过期'),
        ('cancelled', '已取消'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    trigger_condition = models.TextField()
    trigger_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    confidence_score = models.DecimalField(max_digits=3, decimal_places=2)
    status = models.CharField(max_length=10, choices=ALERT_STATUS, default='pending')
    triggered_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = '市场提醒'
        verbose_name_plural = '市场提醒'
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.symbol.symbol} - {self.get_alert_type_display()}"


class DecisionRecord(TimeStampedModel):
    """
    Trading decision records from LLM analysis.
    """
    DECISION_STATUS = [
        ('pending_confirmation', '等待确认'),
        ('confirmed_accepted', '已接受'),
        ('confirmed_rejected', '已拒绝'),
        ('confirmed_modified', '已修改'),
        ('expired', '已过期'),
    ]
    
    USER_ACTIONS = [
        ('accepted', '接受'),
        ('rejected', '拒绝'),
        ('modified', '修改'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='decisions')
    alert = models.ForeignKey(MarketAlert, on_delete=models.CASCADE, related_name='decisions')
    
    # Market data snapshot at decision time
    market_data = models.JSONField()
    
    # LLM analysis result
    llm_advice = models.JSONField()
    
    # User decision
    status = models.CharField(max_length=20, choices=DECISION_STATUS, default='pending_confirmation')
    user_action = models.CharField(max_length=10, choices=USER_ACTIONS, null=True, blank=True)
    user_notes = models.TextField(blank=True)
    modified_params = models.JSONField(null=True, blank=True)
    
    # Decision metadata
    expires_at = models.DateTimeField(default=lambda: timezone.now() + timezone.timedelta(hours=24))
    confirmed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = '交易决策'
        verbose_name_plural = '交易决策'
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.alert.symbol.symbol} - {self.get_status_display()}"
        
    def is_expired(self):
        return timezone.now() > self.expires_at and self.status == 'pending_confirmation'


class SystemConfiguration(TimeStampedModel):
    """
    System-wide configuration settings.
    """
    CONFIG_TYPES = [
        ('api_limits', 'API限制'),
        ('risk_management', '风险管理'),
        ('notification', '通知设置'),
        ('market_data', '市场数据'),
        ('trading', '交易设置'),
    ]
    
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES)
    key = models.CharField(max_length=50)
    value = models.JSONField()
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = '系统配置'
        verbose_name_plural = '系统配置'
        unique_together = ['config_type', 'key']
        
    def __str__(self):
        return f"{self.get_config_type_display()} - {self.key}"


class ActivityLog(TimeStampedModel):
    """
    System activity and audit log.
    """
    LOG_LEVELS = [
        ('DEBUG', 'Debug'),
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
        ('CRITICAL', 'Critical'),
    ]
    
    LOG_CATEGORIES = [
        ('trading', '交易'),
        ('market_data', '市场数据'),
        ('notification', '通知'),
        ('user_action', '用户操作'),
        ('system', '系统'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    level = models.CharField(max_length=10, choices=LOG_LEVELS)
    category = models.CharField(max_length=20, choices=LOG_CATEGORIES)
    action = models.CharField(max_length=100)
    description = models.TextField()
    metadata = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        verbose_name = '活动日志'
        verbose_name_plural = '活动日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['level', 'category', '-created_at']),
            models.Index(fields=['user', '-created_at']),
        ]
        
    def __str__(self):
        return f"{self.level} - {self.action}"