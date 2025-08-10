"""
LLM service for trading analysis using OpenAI API.
"""
import json
import asyncio
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
import openai
import logging

from apps.core.models import MarketAlert, DecisionRecord
from apps.market.models import MarketData, TechnicalIndicator, SupportResistance

logger = logging.getLogger(__name__)


@dataclass
class TradingAdvice:
    """Trading advice data structure."""
    recommendation: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float
    entry_price: float
    stop_loss: float
    take_profit: float
    position_size: str
    reasoning: str
    risk_assessment: str
    holding_period: str
    key_levels: Dict[str, List[float]]


class LLMTradingAssistant:
    """
    AI-powered trading assistant using OpenAI GPT.
    """
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        
    def get_system_prompt(self, user_preferences: Dict = None) -> str:
        """Generate system prompt based on user preferences."""
        base_prompt = """
你是一个专业的加密货币交易分析师，具有多年的技术分析和风险管理经验。
基于提供的市场数据和技术指标，给出详细而专业的交易建议。

你的分析应该包括：
1. 市场趋势判断（多头/空头/震荡）
2. 技术指标解读（RSI, MACD, 布林带等）
3. 支撑阻力位分析
4. 风险评估和资金管理建议
5. 具体的进场、止损、止盈价位
6. 详细的分析理由和逻辑

分析原则：
- 始终优先考虑风险控制
- 基于数据和逻辑，避免情绪化判断
- 考虑多个时间框架的一致性
- 提供可执行的具体建议
- 明确说明不确定性和风险

请严格按照以下JSON格式返回分析结果：
{
  "recommendation": "BUY/SELL/HOLD",
  "confidence": 0.85,
  "entry_price": 67500.0,
  "stop_loss": 65000.0,
  "take_profit": 72000.0,
  "position_size": "2%",
  "reasoning": "详细分析理由，包括技术面和基本面因素...",
  "risk_assessment": "风险评估，包括主要风险因素和应对措施...",
  "holding_period": "3-7天",
  "key_levels": {
    "support": [65000, 63500],
    "resistance": [70000, 72500]
  }
}
"""
        
        # Customize prompt based on user preferences
        if user_preferences:
            risk_level = user_preferences.get('risk_tolerance', 'medium')
            
            if risk_level == 'low':
                base_prompt += "\n\n特别注意：该用户偏好低风险投资，请：\n"
                base_prompt += "- 推荐较小的仓位大小（≤1%）\n"
                base_prompt += "- 设置较紧的止损（≤3%）\n"
                base_prompt += "- 优先选择高确定性的交易机会\n"
                base_prompt += "- 详细说明风险控制措施"
                
            elif risk_level == 'high':
                base_prompt += "\n\n特别注意：该用户可接受高风险投资，但仍需：\n"
                base_prompt += "- 合理的仓位管理（≤5%）\n"
                base_prompt += "- 明确的风险收益比（≥1:2）\n"
                base_prompt += "- 强调潜在的损失风险\n"
        
        return base_prompt
    
    def build_analysis_prompt(self, market_data: Dict, alert: MarketAlert) -> str:
        """Build detailed analysis prompt with market data."""
        
        prompt = f"""
## 市场数据分析请求

**交易对**: {alert.symbol.symbol}
**当前价格**: ${market_data.get('current_price', 'N/A')}
**触发条件**: {alert.trigger_condition}
**置信度**: {alert.confidence_score}
**触发时间**: {alert.triggered_at}

### 价格数据
- 24小时变化: {market_data.get('change_24h', 'N/A')}%
- 24小时最高: ${market_data.get('high_24h', 'N/A')}
- 24小时最低: ${market_data.get('low_24h', 'N/A')}
- 24小时成交量: {market_data.get('volume_24h', 'N/A')}

### 技术指标
- RSI (14): {market_data.get('rsi', 'N/A')}
- MACD: {market_data.get('macd', 'N/A')}
- 布林带: {market_data.get('bollinger_bands', 'N/A')}

### 关键价位
- 支撑位: {market_data.get('support_levels', [])}
- 阻力位: {market_data.get('resistance_levels', [])}

### 市场环境
- 市场趋势: {market_data.get('trend', '待分析')}
- 成交量趋势: {market_data.get('volume_trend', '待分析')}
- 波动率: {market_data.get('volatility', '待分析')}

### 近期价格行为
{market_data.get('recent_price_action', '过去24小时价格在支撑阻力区间内波动')}

### 特殊考虑因素
- 当前市场情绪: {market_data.get('market_sentiment', '中性')}
- 重要新闻事件: {market_data.get('news_events', '无重大消息')}
- 宏观经济因素: {market_data.get('macro_factors', '考虑整体市场环境')}

请基于以上数据，给出专业的交易建议和详细分析理由。
特别关注风险控制和仓位管理建议。
"""
        
        return prompt
    
    async def analyze_opportunity(self, market_data: Dict, alert: MarketAlert, 
                                user_preferences: Dict = None) -> Optional[TradingAdvice]:
        """
        Analyze trading opportunity using LLM.
        """
        try:
            # Build prompts
            system_prompt = self.get_system_prompt(user_preferences)
            analysis_prompt = self.build_analysis_prompt(market_data, alert)
            
            # Call OpenAI API
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": analysis_prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            # Parse response
            analysis_result = json.loads(response.choices[0].message.content)
            
            # Validate and create TradingAdvice object
            advice = TradingAdvice(
                recommendation=analysis_result.get('recommendation', 'HOLD'),
                confidence=float(analysis_result.get('confidence', 0.5)),
                entry_price=float(analysis_result.get('entry_price', market_data.get('current_price', 0))),
                stop_loss=float(analysis_result.get('stop_loss', 0)),
                take_profit=float(analysis_result.get('take_profit', 0)),
                position_size=analysis_result.get('position_size', '1%'),
                reasoning=analysis_result.get('reasoning', ''),
                risk_assessment=analysis_result.get('risk_assessment', ''),
                holding_period=analysis_result.get('holding_period', '未指定'),
                key_levels=analysis_result.get('key_levels', {'support': [], 'resistance': []})
            )
            
            logger.info(f"LLM analysis completed for {alert.symbol.symbol}: {advice.recommendation}")
            return advice
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return None
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return None
    
    async def analyze_batch_opportunities(self, alerts: List[MarketAlert], 
                                        user_preferences: Dict = None) -> Dict[str, TradingAdvice]:
        """
        Analyze multiple trading opportunities in batch.
        """
        results = {}
        
        # Process alerts concurrently with rate limiting
        semaphore = asyncio.Semaphore(3)  # Limit concurrent requests
        
        async def process_alert(alert):
            async with semaphore:
                market_data = await self.collect_market_data(alert.symbol.symbol)
                advice = await self.analyze_opportunity(market_data, alert, user_preferences)
                return alert.id, advice
        
        tasks = [process_alert(alert) for alert in alerts]
        completed_tasks = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in completed_tasks:
            if isinstance(result, Exception):
                logger.error(f"Batch analysis error: {result}")
                continue
                
            alert_id, advice = result
            if advice:
                results[str(alert_id)] = advice
        
        return results
    
    async def collect_market_data(self, symbol: str) -> Dict[str, Any]:
        """
        Collect comprehensive market data for analysis.
        """
        try:
            from apps.core.models import TradingSymbol
            symbol_obj = TradingSymbol.objects.get(symbol=symbol)
            
            # Get latest market data
            latest_market_data = MarketData.objects.filter(
                symbol=symbol_obj
            ).order_by('-timestamp').first()
            
            if not latest_market_data:
                return {}
            
            # Get technical indicators
            indicators = {}
            latest_indicators = TechnicalIndicator.objects.filter(
                symbol=symbol_obj,
                timestamp__gte=timezone.now() - timezone.timedelta(hours=1)
            ).order_by('-timestamp')
            
            for indicator in latest_indicators:
                indicators[indicator.indicator_type] = indicator.value
            
            # Get support/resistance levels
            support_levels = list(SupportResistance.objects.filter(
                symbol=symbol_obj,
                level_type='support',
                is_broken=False
            ).values_list('price_level', flat=True))
            
            resistance_levels = list(SupportResistance.objects.filter(
                symbol=symbol_obj,
                level_type='resistance',
                is_broken=False
            ).values_list('price_level', flat=True))
            
            # Compile market data
            market_data = {
                'current_price': float(latest_market_data.price),
                'change_24h': float(latest_market_data.change_24h),
                'high_24h': float(latest_market_data.high_24h),
                'low_24h': float(latest_market_data.low_24h),
                'volume_24h': float(latest_market_data.volume_24h),
                'rsi': indicators.get('rsi', {}).get('rsi'),
                'macd': indicators.get('macd'),
                'bollinger_bands': indicators.get('bb'),
                'support_levels': [float(level) for level in support_levels],
                'resistance_levels': [float(level) for level in resistance_levels],
                'timestamp': latest_market_data.timestamp.isoformat()
            }
            
            # Add trend analysis
            market_data['trend'] = self.determine_trend(latest_market_data, indicators)
            market_data['volume_trend'] = self.analyze_volume_trend(symbol_obj)
            market_data['volatility'] = self.calculate_volatility(symbol_obj)
            
            return market_data
            
        except Exception as e:
            logger.error(f"Error collecting market data for {symbol}: {e}")
            return {}
    
    def determine_trend(self, market_data: MarketData, indicators: Dict) -> str:
        """Determine market trend based on price and indicators."""
        try:
            # Simple trend determination based on price change and indicators
            change_24h = float(market_data.change_24h)
            
            # Check RSI
            rsi_data = indicators.get('rsi', {})
            rsi_value = rsi_data.get('rsi') if rsi_data else None
            
            # Check MACD
            macd_data = indicators.get('macd', {})
            macd_histogram = macd_data.get('histogram') if macd_data else None
            
            if change_24h > 2 and (not rsi_value or rsi_value < 70) and (not macd_histogram or macd_histogram > 0):
                return '上升趋势'
            elif change_24h < -2 and (not rsi_value or rsi_value > 30) and (not macd_histogram or macd_histogram < 0):
                return '下降趋势'
            else:
                return '震荡趋势'
                
        except Exception:
            return '趋势不明'
    
    def analyze_volume_trend(self, symbol_obj) -> str:
        """Analyze volume trend."""
        try:
            # Get recent market data for volume analysis
            recent_data = MarketData.objects.filter(
                symbol=symbol_obj
            ).order_by('-timestamp')[:24]  # Last 24 records
            
            if len(recent_data) < 10:
                return '数据不足'
            
            recent_volumes = [float(data.volume_24h) for data in recent_data]
            avg_volume = sum(recent_volumes) / len(recent_volumes)
            latest_volume = recent_volumes[0]
            
            if latest_volume > avg_volume * 1.5:
                return '放量'
            elif latest_volume < avg_volume * 0.7:
                return '缩量'
            else:
                return '正常'
                
        except Exception:
            return '无法分析'
    
    def calculate_volatility(self, symbol_obj) -> str:
        """Calculate price volatility."""
        try:
            # Get recent price data
            recent_data = MarketData.objects.filter(
                symbol=symbol_obj
            ).order_by('-timestamp')[:24]
            
            if len(recent_data) < 10:
                return '数据不足'
            
            prices = [float(data.price) for data in recent_data]
            
            # Calculate simple volatility measure
            price_changes = [abs((prices[i] - prices[i+1]) / prices[i+1]) for i in range(len(prices)-1)]
            avg_volatility = sum(price_changes) / len(price_changes)
            
            if avg_volatility > 0.03:  # 3%
                return '高波动'
            elif avg_volatility > 0.015:  # 1.5%
                return '中等波动'
            else:
                return '低波动'
                
        except Exception:
            return '无法计算'


class DecisionEngine:
    """
    Decision engine that combines market monitoring with LLM analysis.
    """
    
    def __init__(self):
        self.llm_assistant = LLMTradingAssistant()
    
    async def process_alert(self, alert: MarketAlert, user_preferences: Dict = None) -> DecisionRecord:
        """
        Process a market alert and create a decision record.
        """
        try:
            # Collect market data
            market_data = await self.llm_assistant.collect_market_data(alert.symbol.symbol)
            
            # Get LLM analysis
            advice = await self.llm_assistant.analyze_opportunity(market_data, alert, user_preferences)
            
            if not advice:
                logger.error(f"Failed to get LLM advice for alert {alert.id}")
                return None
            
            # Create decision record
            decision_record = DecisionRecord.objects.create(
                user=alert.user,
                alert=alert,
                market_data=market_data,
                llm_advice={
                    'recommendation': advice.recommendation,
                    'confidence': advice.confidence,
                    'entry_price': advice.entry_price,
                    'stop_loss': advice.stop_loss,
                    'take_profit': advice.take_profit,
                    'position_size': advice.position_size,
                    'reasoning': advice.reasoning,
                    'risk_assessment': advice.risk_assessment,
                    'holding_period': advice.holding_period,
                    'key_levels': advice.key_levels
                },
                status='pending_confirmation'
            )
            
            logger.info(f"Created decision record {decision_record.id} for alert {alert.id}")
            return decision_record
            
        except Exception as e:
            logger.error(f"Error processing alert {alert.id}: {e}")
            return None
    
    async def process_multiple_alerts(self, alerts: List[MarketAlert], 
                                    user_preferences: Dict = None) -> List[DecisionRecord]:
        """
        Process multiple alerts efficiently.
        """
        decision_records = []
        
        for alert in alerts:
            decision = await self.process_alert(alert, user_preferences)
            if decision:
                decision_records.append(decision)
                
                # Mark alert as processed
                alert.status = 'triggered'
                alert.triggered_at = timezone.now()
                alert.save()
        
        return decision_records


# Global instances
llm_assistant = LLMTradingAssistant()
decision_engine = DecisionEngine()