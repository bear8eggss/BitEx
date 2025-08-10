"""
Celery tasks for market data processing.
"""
from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import asyncio

from .services import market_processor, binance_service
from .models import MarketData, KlineData, TechnicalIndicator
from apps.core.models import TradingSymbol

logger = get_task_logger(__name__)


@shared_task(bind=True, max_retries=3)
def monitor_market_data(self):
    """
    Monitor and update real-time market data.
    """
    try:
        # Get active symbols
        symbols = list(TradingSymbol.objects.filter(is_active=True).values_list('symbol', flat=True))
        
        if not symbols:
            logger.info("No active symbols found")
            return
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(market_processor.update_market_data(symbols))
            logger.info(f"Updated market data for {len(symbols)} symbols")
        finally:
            loop.close()
            
    except Exception as exc:
        logger.error(f"Error monitoring market data: {exc}")
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
def update_kline_data(self, symbol: str, interval: str = '1h', limit: int = 100):
    """
    Update kline data for a specific symbol.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(market_processor.update_kline_data(symbol, interval, limit))
            logger.info(f"Updated kline data for {symbol} {interval}")
        finally:
            loop.close()
            
    except Exception as exc:
        logger.error(f"Error updating kline data for {symbol}: {exc}")
        raise self.retry(exc=exc, countdown=30 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
def calculate_technical_indicators(self, symbol: str, interval: str = '1h'):
    """
    Calculate technical indicators for a symbol.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(market_processor.calculate_technical_indicators(symbol, interval))
            logger.info(f"Calculated indicators for {symbol} {interval}")
        finally:
            loop.close()
            
    except Exception as exc:
        logger.error(f"Error calculating indicators for {symbol}: {exc}")
        raise self.retry(exc=exc, countdown=30 * (2 ** self.request.retries))


@shared_task
def update_all_symbols_data():
    """
    Update market data for all active symbols.
    """
    try:
        symbols = TradingSymbol.objects.filter(is_active=True)
        
        for symbol in symbols:
            # Update kline data
            update_kline_data.delay(symbol.symbol, '1h')
            update_kline_data.delay(symbol.symbol, '4h')
            update_kline_data.delay(symbol.symbol, '1d')
            
            # Calculate indicators
            calculate_technical_indicators.delay(symbol.symbol, '1h')
            calculate_technical_indicators.delay(symbol.symbol, '4h')
            calculate_technical_indicators.delay(symbol.symbol, '1d')
        
        logger.info(f"Scheduled updates for {len(symbols)} symbols")
        
    except Exception as e:
        logger.error(f"Error scheduling symbol updates: {e}")


@shared_task
def cleanup_old_market_data():
    """
    Clean up old market data to manage database size.
    """
    try:
        # Delete market data older than 30 days
        cutoff_date = timezone.now() - timedelta(days=30)
        
        deleted_market_data = MarketData.objects.filter(
            created_at__lt=cutoff_date
        ).delete()
        
        logger.info(f"Deleted {deleted_market_data[0]} old market data records")
        
        # Delete kline data older than 90 days for small timeframes
        cutoff_kline_date = timezone.now() - timedelta(days=90)
        
        deleted_klines = KlineData.objects.filter(
            created_at__lt=cutoff_kline_date,
            interval__in=['1m', '3m', '5m', '15m']  # Only small timeframes
        ).delete()
        
        logger.info(f"Deleted {deleted_klines[0]} old kline records")
        
        # Delete indicators older than 60 days
        cutoff_indicators_date = timezone.now() - timedelta(days=60)
        
        deleted_indicators = TechnicalIndicator.objects.filter(
            created_at__lt=cutoff_indicators_date
        ).delete()
        
        logger.info(f"Deleted {deleted_indicators[0]} old indicator records")
        
    except Exception as e:
        logger.error(f"Error cleaning up old data: {e}")


@shared_task(bind=True, max_retries=5)
def start_websocket_stream(self, symbols: list):
    """
    Start WebSocket stream for real-time data.
    """
    try:
        if not symbols:
            symbols = list(TradingSymbol.objects.filter(is_active=True).values_list('symbol', flat=True))
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(
                binance_service.start_websocket_stream(
                    symbols, 
                    market_processor.websocket_message_handler
                )
            )
        finally:
            loop.close()
            
    except Exception as exc:
        logger.error(f"WebSocket stream error: {exc}")
        # Retry with increasing delay
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def detect_market_patterns():
    """
    Detect market patterns and anomalies.
    """
    try:
        from .pattern_detection import PatternDetector
        
        detector = PatternDetector()
        symbols = TradingSymbol.objects.filter(is_active=True)
        
        for symbol in symbols:
            # Detect patterns on different timeframes
            for interval in ['1h', '4h', '1d']:
                patterns = detector.detect_patterns(symbol.symbol, interval)
                
                if patterns:
                    logger.info(f"Detected {len(patterns)} patterns for {symbol.symbol} {interval}")
        
    except Exception as e:
        logger.error(f"Error detecting patterns: {e}")


@shared_task
def update_market_sentiment():
    """
    Update market sentiment indicators.
    """
    try:
        from .sentiment_analyzer import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer()
        symbols = TradingSymbol.objects.filter(is_active=True)[:10]  # Top 10 symbols
        
        for symbol in symbols:
            sentiment_data = analyzer.get_sentiment_data(symbol.symbol)
            
            if sentiment_data:
                from .models import MarketSentiment
                
                MarketSentiment.objects.create(
                    symbol=symbol,
                    **sentiment_data
                )
                
                logger.info(f"Updated sentiment for {symbol.symbol}")
        
    except Exception as e:
        logger.error(f"Error updating sentiment: {e}")


@shared_task
def analyze_volume_profile():
    """
    Analyze volume profile for key price levels.
    """
    try:
        from .volume_analyzer import VolumeAnalyzer
        
        analyzer = VolumeAnalyzer()
        symbols = TradingSymbol.objects.filter(is_active=True)
        
        for symbol in symbols:
            # Analyze volume profile for the last 7 days
            profile_data = analyzer.calculate_volume_profile(symbol.symbol, days=7)
            
            if profile_data:
                logger.info(f"Updated volume profile for {symbol.symbol}")
        
    except Exception as e:
        logger.error(f"Error analyzing volume profile: {e}")