"""
Market data models for BitEx application.
"""
from django.db import models
from django.utils import timezone
from apps.core.models import TimeStampedModel, TradingSymbol
import uuid


class MarketData(TimeStampedModel):
    """
    Real-time market data storage.
    """
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='market_data')
    price = models.DecimalField(max_digits=20, decimal_places=8)
    bid_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    ask_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    volume_24h = models.DecimalField(max_digits=30, decimal_places=8)
    change_24h = models.DecimalField(max_digits=10, decimal_places=4)  # Percentage
    high_24h = models.DecimalField(max_digits=20, decimal_places=8)
    low_24h = models.DecimalField(max_digits=20, decimal_places=8)
    timestamp = models.DateTimeField(default=timezone.now)
    
    class Meta:
        verbose_name = '市场数据'
        verbose_name_plural = '市场数据'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['symbol', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} - ${self.price}"


class KlineData(TimeStampedModel):
    """
    Kline/Candlestick data storage.
    """
    INTERVALS = [
        ('1m', '1分钟'),
        ('3m', '3分钟'),
        ('5m', '5分钟'),
        ('15m', '15分钟'),
        ('30m', '30分钟'),
        ('1h', '1小时'),
        ('2h', '2小时'),
        ('4h', '4小时'),
        ('6h', '6小时'),
        ('8h', '8小时'),
        ('12h', '12小时'),
        ('1d', '1天'),
        ('3d', '3天'),
        ('1w', '1周'),
        ('1M', '1月'),
    ]
    
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='klines')
    interval = models.CharField(max_length=3, choices=INTERVALS)
    open_time = models.DateTimeField()
    close_time = models.DateTimeField()
    open_price = models.DecimalField(max_digits=20, decimal_places=8)
    high_price = models.DecimalField(max_digits=20, decimal_places=8)
    low_price = models.DecimalField(max_digits=20, decimal_places=8)
    close_price = models.DecimalField(max_digits=20, decimal_places=8)
    volume = models.DecimalField(max_digits=30, decimal_places=8)
    quote_volume = models.DecimalField(max_digits=30, decimal_places=8)
    trade_count = models.IntegerField(default=0)
    
    class Meta:
        verbose_name = 'K线数据'
        verbose_name_plural = 'K线数据'
        unique_together = ['symbol', 'interval', 'open_time']
        ordering = ['-open_time']
        indexes = [
            models.Index(fields=['symbol', 'interval', '-open_time']),
            models.Index(fields=['-open_time']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} {self.interval} - {self.open_time}"


class TechnicalIndicator(TimeStampedModel):
    """
    Technical indicators data storage.
    """
    INDICATOR_TYPES = [
        ('rsi', 'RSI'),
        ('macd', 'MACD'),
        ('bb', '布林带'),
        ('ma', '移动平均'),
        ('ema', '指数移动平均'),
        ('stoch', '随机指标'),
        ('atr', '真实波动范围'),
        ('obv', '能量潮'),
    ]
    
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='indicators')
    indicator_type = models.CharField(max_length=10, choices=INDICATOR_TYPES)
    interval = models.CharField(max_length=3, choices=KlineData.INTERVALS)
    period = models.IntegerField(default=14)
    value = models.JSONField()  # Store indicator values as JSON
    timestamp = models.DateTimeField()
    
    class Meta:
        verbose_name = '技术指标'
        verbose_name_plural = '技术指标'
        unique_together = ['symbol', 'indicator_type', 'interval', 'period', 'timestamp']
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['symbol', 'indicator_type', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} {self.get_indicator_type_display()} - {self.timestamp}"


class SupportResistance(TimeStampedModel):
    """
    Support and resistance levels.
    """
    LEVEL_TYPES = [
        ('support', '支撑位'),
        ('resistance', '阻力位'),
    ]
    
    STRENGTH_LEVELS = [
        ('weak', '弱'),
        ('medium', '中等'),
        ('strong', '强'),
    ]
    
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='levels')
    level_type = models.CharField(max_length=10, choices=LEVEL_TYPES)
    price_level = models.DecimalField(max_digits=20, decimal_places=8)
    strength = models.CharField(max_length=10, choices=STRENGTH_LEVELS)
    touch_count = models.IntegerField(default=1)
    last_touched = models.DateTimeField()
    is_broken = models.BooleanField(default=False)
    broken_at = models.DateTimeField(null=True, blank=True)
    timeframe = models.CharField(max_length=3, choices=KlineData.INTERVALS, default='1d')
    
    class Meta:
        verbose_name = '支撑阻力位'
        verbose_name_plural = '支撑阻力位'
        ordering = ['-last_touched']
        indexes = [
            models.Index(fields=['symbol', 'level_type', 'is_broken']),
            models.Index(fields=['-last_touched']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} {self.get_level_type_display()} ${self.price_level}"


class MarketPattern(TimeStampedModel):
    """
    Market pattern recognition results.
    """
    PATTERN_TYPES = [
        ('double_top', '双顶'),
        ('double_bottom', '双底'),
        ('head_shoulders', '头肩顶'),
        ('inverse_head_shoulders', '倒头肩'),
        ('triangle', '三角形'),
        ('wedge', '楔形'),
        ('flag', '旗形'),
        ('pennant', '三角旗'),
        ('cup_handle', '杯柄'),
        ('breakout', '突破'),
        ('breakdown', '跌破'),
    ]
    
    PATTERN_STATUS = [
        ('forming', '形成中'),
        ('completed', '已完成'),
        ('failed', '失效'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='patterns')
    pattern_type = models.CharField(max_length=20, choices=PATTERN_TYPES)
    timeframe = models.CharField(max_length=3, choices=KlineData.INTERVALS)
    status = models.CharField(max_length=10, choices=PATTERN_STATUS, default='forming')
    confidence_score = models.DecimalField(max_digits=3, decimal_places=2)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    key_levels = models.JSONField()  # Store important price levels
    target_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    stop_loss = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    description = models.TextField()
    
    class Meta:
        verbose_name = '市场模式'
        verbose_name_plural = '市场模式'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['symbol', 'pattern_type', 'status']),
            models.Index(fields=['-created_at']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} - {self.get_pattern_type_display()}"


class VolumeProfile(TimeStampedModel):
    """
    Volume profile data for identifying key price levels.
    """
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='volume_profiles')
    timeframe = models.CharField(max_length=3, choices=KlineData.INTERVALS)
    price_level = models.DecimalField(max_digits=20, decimal_places=8)
    volume = models.DecimalField(max_digits=30, decimal_places=8)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)  # Volume percentage at this level
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    
    class Meta:
        verbose_name = '成交量分布'
        verbose_name_plural = '成交量分布'
        unique_together = ['symbol', 'timeframe', 'price_level', 'start_time']
        ordering = ['-volume']
        indexes = [
            models.Index(fields=['symbol', 'timeframe', '-volume']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} Volume Profile ${self.price_level}"


class MarketSentiment(TimeStampedModel):
    """
    Market sentiment indicators.
    """
    symbol = models.ForeignKey(TradingSymbol, on_delete=models.CASCADE, related_name='sentiment')
    fear_greed_index = models.IntegerField(null=True, blank=True)  # 0-100
    funding_rate = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    long_short_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    open_interest = models.DecimalField(max_digits=30, decimal_places=8, null=True, blank=True)
    liquidation_data = models.JSONField(null=True, blank=True)
    social_sentiment = models.JSONField(null=True, blank=True)  # Twitter, Reddit sentiment
    
    class Meta:
        verbose_name = '市场情绪'
        verbose_name_plural = '市场情绪'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['symbol', '-created_at']),
        ]
        
    def __str__(self):
        return f"{self.symbol.symbol} Sentiment - {self.created_at}"