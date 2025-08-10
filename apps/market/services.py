"""
Market data services for BitEx application.
"""
import asyncio
import websockets
import json
import pandas as pd
import numpy as np
import talib
from decimal import Decimal
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from binance import AsyncClient, BinanceSocketManager
from binance.exceptions import BinanceAPIException
import logging

from .models import (
    MarketData, KlineData, TechnicalIndicator, 
    SupportResistance, MarketPattern, VolumeProfile, MarketSentiment
)
from apps.core.models import TradingSymbol

logger = logging.getLogger(__name__)


class BinanceDataService:
    """
    Service for fetching and processing Binance market data.
    """
    
    def __init__(self):
        self.api_key = settings.BINANCE_API_KEY
        self.secret_key = settings.BINANCE_SECRET_KEY
        self.testnet = settings.BINANCE_TESTNET
        self.client = None
        self.socket_manager = None
        
    async def init_client(self):
        """Initialize Binance async client."""
        if not self.client:
            self.client = await AsyncClient.create(
                api_key=self.api_key,
                api_secret=self.secret_key,
                testnet=self.testnet
            )
            self.socket_manager = BinanceSocketManager(self.client)
    
    async def close_client(self):
        """Close Binance client connection."""
        if self.client:
            await self.client.close_connection()
            self.client = None
            self.socket_manager = None
    
    async def fetch_current_prices(self, symbols: List[str] = None) -> Dict[str, Dict]:
        """
        Fetch current prices for specified symbols.
        """
        await self.init_client()
        
        try:
            if symbols:
                # Fetch specific symbols
                tickers = []
                for symbol in symbols:
                    ticker = await self.client.get_symbol_ticker(symbol=symbol)
                    ticker_24h = await self.client.get_ticker(symbol=symbol)
                    
                    tickers.append({
                        'symbol': symbol,
                        'price': float(ticker['price']),
                        'change_24h': float(ticker_24h['priceChangePercent']),
                        'volume_24h': float(ticker_24h['volume']),
                        'high_24h': float(ticker_24h['highPrice']),
                        'low_24h': float(ticker_24h['lowPrice']),
                    })
            else:
                # Fetch all active symbols
                tickers_data = await self.client.get_ticker()
                tickers = []
                
                for ticker in tickers_data:
                    if ticker['symbol'].endswith('USDT'):  # Focus on USDT pairs
                        tickers.append({
                            'symbol': ticker['symbol'],
                            'price': float(ticker['lastPrice']),
                            'change_24h': float(ticker['priceChangePercent']),
                            'volume_24h': float(ticker['volume']),
                            'high_24h': float(ticker['highPrice']),
                            'low_24h': float(ticker['lowPrice']),
                        })
            
            # Cache the data
            cache_key = f"prices_{'_'.join(symbols) if symbols else 'all'}"
            cache.set(cache_key, tickers, timeout=60)  # Cache for 1 minute
            
            return {ticker['symbol']: ticker for ticker in tickers}
            
        except BinanceAPIException as e:
            logger.error(f"Binance API error: {e}")
            return {}
        except Exception as e:
            logger.error(f"Error fetching prices: {e}")
            return {}
    
    async def fetch_kline_data(self, symbol: str, interval: str, limit: int = 500) -> List[Dict]:
        """
        Fetch kline/candlestick data for a symbol.
        """
        await self.init_client()
        
        try:
            klines = await self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=limit
            )
            
            kline_data = []
            for kline in klines:
                kline_data.append({
                    'open_time': datetime.fromtimestamp(kline[0] / 1000, tz=timezone.utc),
                    'close_time': datetime.fromtimestamp(kline[6] / 1000, tz=timezone.utc),
                    'open_price': float(kline[1]),
                    'high_price': float(kline[2]),
                    'low_price': float(kline[3]),
                    'close_price': float(kline[4]),
                    'volume': float(kline[5]),
                    'quote_volume': float(kline[7]),
                    'trade_count': int(kline[8]),
                })
            
            return kline_data
            
        except BinanceAPIException as e:
            logger.error(f"Error fetching klines for {symbol}: {e}")
            return []
    
    async def start_websocket_stream(self, symbols: List[str], callback):
        """
        Start WebSocket stream for real-time data.
        """
        await self.init_client()
        
        try:
            # Create streams for ticker data
            streams = [f"{symbol.lower()}@ticker" for symbol in symbols]
            
            ts = self.socket_manager.multiplex_socket(streams)
            
            async with ts as tscm:
                while True:
                    msg = await tscm.recv()
                    if msg:
                        await callback(msg)
                        
        except Exception as e:
            logger.error(f"WebSocket stream error: {e}")
            # Attempt to reconnect after a delay
            await asyncio.sleep(5)
            await self.start_websocket_stream(symbols, callback)


class TechnicalAnalysisService:
    """
    Service for technical analysis calculations.
    """
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> Optional[float]:
        """Calculate RSI indicator."""
        if len(prices) < period + 1:
            return None
            
        try:
            prices_array = np.array(prices, dtype=float)
            rsi_values = talib.RSI(prices_array, timeperiod=period)
            return float(rsi_values[-1]) if not np.isnan(rsi_values[-1]) else None
        except Exception as e:
            logger.error(f"Error calculating RSI: {e}")
            return None
    
    @staticmethod
    def calculate_macd(prices: List[float], fast_period: int = 12, 
                      slow_period: int = 26, signal_period: int = 9) -> Optional[Dict]:
        """Calculate MACD indicator."""
        if len(prices) < slow_period + signal_period:
            return None
            
        try:
            prices_array = np.array(prices, dtype=float)
            macd, macdsignal, macdhist = talib.MACD(
                prices_array, 
                fastperiod=fast_period,
                slowperiod=slow_period, 
                signalperiod=signal_period
            )
            
            if np.isnan(macd[-1]) or np.isnan(macdsignal[-1]) or np.isnan(macdhist[-1]):
                return None
                
            return {
                'macd': float(macd[-1]),
                'signal': float(macdsignal[-1]),
                'histogram': float(macdhist[-1])
            }
        except Exception as e:
            logger.error(f"Error calculating MACD: {e}")
            return None
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, 
                                 std_dev: int = 2) -> Optional[Dict]:
        """Calculate Bollinger Bands."""
        if len(prices) < period:
            return None
            
        try:
            prices_array = np.array(prices, dtype=float)
            upper, middle, lower = talib.BBANDS(
                prices_array, 
                timeperiod=period, 
                nbdevup=std_dev, 
                nbdevdn=std_dev
            )
            
            if np.isnan(upper[-1]) or np.isnan(middle[-1]) or np.isnan(lower[-1]):
                return None
                
            return {
                'upper': float(upper[-1]),
                'middle': float(middle[-1]),
                'lower': float(lower[-1])
            }
        except Exception as e:
            logger.error(f"Error calculating Bollinger Bands: {e}")
            return None
    
    @staticmethod
    def identify_support_resistance(highs: List[float], lows: List[float], 
                                  window: int = 10) -> Dict[str, List[float]]:
        """Identify support and resistance levels."""
        try:
            highs_array = np.array(highs)
            lows_array = np.array(lows)
            
            # Find local maxima and minima
            resistance_levels = []
            support_levels = []
            
            for i in range(window, len(highs_array) - window):
                # Check for resistance (local maxima)
                if all(highs_array[i] >= highs_array[i-window:i]) and \
                   all(highs_array[i] >= highs_array[i+1:i+window+1]):
                    resistance_levels.append(float(highs_array[i]))
                
                # Check for support (local minima)
                if all(lows_array[i] <= lows_array[i-window:i]) and \
                   all(lows_array[i] <= lows_array[i+1:i+window+1]):
                    support_levels.append(float(lows_array[i]))
            
            return {
                'resistance': sorted(set(resistance_levels), reverse=True),
                'support': sorted(set(support_levels))
            }
            
        except Exception as e:
            logger.error(f"Error identifying support/resistance: {e}")
            return {'resistance': [], 'support': []}
    
    @staticmethod
    def detect_breakout(current_price: float, resistance_level: float, 
                       support_level: float, threshold: float = 0.002) -> Optional[str]:
        """Detect price breakouts."""
        try:
            # Check for upward breakout
            if current_price > resistance_level * (1 + threshold):
                return 'BREAKOUT_UP'
            
            # Check for downward breakout
            if current_price < support_level * (1 - threshold):
                return 'BREAKOUT_DOWN'
            
            return None
            
        except Exception as e:
            logger.error(f"Error detecting breakout: {e}")
            return None


class MarketDataProcessor:
    """
    Service for processing and storing market data.
    """
    
    def __init__(self):
        self.binance_service = BinanceDataService()
        self.ta_service = TechnicalAnalysisService()
    
    async def update_market_data(self, symbols: List[str] = None):
        """Update market data for specified symbols."""
        if not symbols:
            # Get all active symbols from database
            symbols = list(TradingSymbol.objects.filter(is_active=True).values_list('symbol', flat=True))
        
        # Fetch current prices
        prices_data = await self.binance_service.fetch_current_prices(symbols)
        
        # Update database
        for symbol_str, data in prices_data.items():
            try:
                symbol = TradingSymbol.objects.get(symbol=symbol_str)
                
                MarketData.objects.create(
                    symbol=symbol,
                    price=Decimal(str(data['price'])),
                    volume_24h=Decimal(str(data['volume_24h'])),
                    change_24h=Decimal(str(data['change_24h'])),
                    high_24h=Decimal(str(data['high_24h'])),
                    low_24h=Decimal(str(data['low_24h'])),
                    timestamp=timezone.now()
                )
                
            except TradingSymbol.DoesNotExist:
                logger.warning(f"Symbol {symbol_str} not found in database")
                continue
            except Exception as e:
                logger.error(f"Error updating market data for {symbol_str}: {e}")
                continue
    
    async def update_kline_data(self, symbol: str, interval: str, limit: int = 100):
        """Update kline data for a symbol."""
        try:
            symbol_obj = TradingSymbol.objects.get(symbol=symbol)
            kline_data = await self.binance_service.fetch_kline_data(symbol, interval, limit)
            
            for kline in kline_data:
                KlineData.objects.update_or_create(
                    symbol=symbol_obj,
                    interval=interval,
                    open_time=kline['open_time'],
                    defaults={
                        'close_time': kline['close_time'],
                        'open_price': Decimal(str(kline['open_price'])),
                        'high_price': Decimal(str(kline['high_price'])),
                        'low_price': Decimal(str(kline['low_price'])),
                        'close_price': Decimal(str(kline['close_price'])),
                        'volume': Decimal(str(kline['volume'])),
                        'quote_volume': Decimal(str(kline['quote_volume'])),
                        'trade_count': kline['trade_count'],
                    }
                )
                
        except TradingSymbol.DoesNotExist:
            logger.error(f"Symbol {symbol} not found")
        except Exception as e:
            logger.error(f"Error updating kline data for {symbol}: {e}")
    
    async def calculate_technical_indicators(self, symbol: str, interval: str):
        """Calculate and store technical indicators."""
        try:
            symbol_obj = TradingSymbol.objects.get(symbol=symbol)
            
            # Get recent kline data
            klines = KlineData.objects.filter(
                symbol=symbol_obj,
                interval=interval
            ).order_by('-open_time')[:100]
            
            if len(klines) < 50:  # Need enough data for calculations
                return
            
            # Extract price data
            prices = [float(k.close_price) for k in reversed(klines)]
            highs = [float(k.high_price) for k in reversed(klines)]
            lows = [float(k.low_price) for k in reversed(klines)]
            
            current_time = timezone.now()
            
            # Calculate RSI
            rsi_value = self.ta_service.calculate_rsi(prices)
            if rsi_value is not None:
                TechnicalIndicator.objects.update_or_create(
                    symbol=symbol_obj,
                    indicator_type='rsi',
                    interval=interval,
                    period=14,
                    timestamp=current_time,
                    defaults={
                        'value': {'rsi': rsi_value}
                    }
                )
            
            # Calculate MACD
            macd_data = self.ta_service.calculate_macd(prices)
            if macd_data:
                TechnicalIndicator.objects.update_or_create(
                    symbol=symbol_obj,
                    indicator_type='macd',
                    interval=interval,
                    period=26,
                    timestamp=current_time,
                    defaults={
                        'value': macd_data
                    }
                )
            
            # Calculate Bollinger Bands
            bb_data = self.ta_service.calculate_bollinger_bands(prices)
            if bb_data:
                TechnicalIndicator.objects.update_or_create(
                    symbol=symbol_obj,
                    indicator_type='bb',
                    interval=interval,
                    period=20,
                    timestamp=current_time,
                    defaults={
                        'value': bb_data
                    }
                )
            
            # Identify support and resistance levels
            levels = self.ta_service.identify_support_resistance(highs, lows)
            
            # Store support levels
            for level in levels['support']:
                SupportResistance.objects.update_or_create(
                    symbol=symbol_obj,
                    level_type='support',
                    price_level=Decimal(str(level)),
                    timeframe=interval,
                    defaults={
                        'strength': 'medium',
                        'touch_count': 1,
                        'last_touched': current_time,
                    }
                )
            
            # Store resistance levels
            for level in levels['resistance']:
                SupportResistance.objects.update_or_create(
                    symbol=symbol_obj,
                    level_type='resistance',
                    price_level=Decimal(str(level)),
                    timeframe=interval,
                    defaults={
                        'strength': 'medium',
                        'touch_count': 1,
                        'last_touched': current_time,
                    }
                )
                
        except Exception as e:
            logger.error(f"Error calculating indicators for {symbol}: {e}")
    
    async def websocket_message_handler(self, msg):
        """Handle incoming WebSocket messages."""
        try:
            data = msg['data']
            symbol = data['s']
            
            # Update real-time price cache
            price_data = {
                'symbol': symbol,
                'price': float(data['c']),
                'change_24h': float(data['P']),
                'volume_24h': float(data['v']),
                'high_24h': float(data['h']),
                'low_24h': float(data['l']),
                'timestamp': timezone.now().isoformat()
            }
            
            cache.set(f"realtime_price_{symbol}", price_data, timeout=300)
            
            # Check for breakouts and patterns
            await self.check_breakout_signals(symbol, float(data['c']))
            
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {e}")
    
    async def check_breakout_signals(self, symbol: str, current_price: float):
        """Check for breakout signals and create alerts."""
        try:
            symbol_obj = TradingSymbol.objects.get(symbol=symbol)
            
            # Get recent support/resistance levels
            resistance_levels = SupportResistance.objects.filter(
                symbol=symbol_obj,
                level_type='resistance',
                is_broken=False
            ).values_list('price_level', flat=True)
            
            support_levels = SupportResistance.objects.filter(
                symbol=symbol_obj,
                level_type='support',
                is_broken=False
            ).values_list('price_level', flat=True)
            
            # Check for breakouts
            for resistance in resistance_levels:
                if current_price > float(resistance) * 1.002:  # 0.2% threshold
                    # Create breakout alert
                    from apps.core.models import MarketAlert
                    
                    MarketAlert.objects.create(
                        user_id=1,  # System alerts for now
                        symbol=symbol_obj,
                        alert_type='BREAKOUT',
                        trigger_condition=f'价格突破阻力位 ${resistance}',
                        trigger_price=Decimal(str(current_price)),
                        confidence_score=Decimal('0.8'),
                        status='triggered',
                        triggered_at=timezone.now()
                    )
                    
                    # Mark resistance as broken
                    SupportResistance.objects.filter(
                        symbol=symbol_obj,
                        price_level=resistance
                    ).update(is_broken=True, broken_at=timezone.now())
            
            for support in support_levels:
                if current_price < float(support) * 0.998:  # 0.2% threshold
                    # Create support break alert
                    MarketAlert.objects.create(
                        user_id=1,  # System alerts for now
                        symbol=symbol_obj,
                        alert_type='SUPPORT_BREAK',
                        trigger_condition=f'价格跌破支撑位 ${support}',
                        trigger_price=Decimal(str(current_price)),
                        confidence_score=Decimal('0.8'),
                        status='triggered',
                        triggered_at=timezone.now()
                    )
                    
                    # Mark support as broken
                    SupportResistance.objects.filter(
                        symbol=symbol_obj,
                        price_level=support
                    ).update(is_broken=True, broken_at=timezone.now())
                    
        except Exception as e:
            logger.error(f"Error checking breakout signals for {symbol}: {e}")


# Global instances
binance_service = BinanceDataService()
market_processor = MarketDataProcessor()