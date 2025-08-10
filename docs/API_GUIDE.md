# BitEx API接口文档

## 概述

BitEx提供RESTful API接口，支持市场数据查询、交易决策管理、通知配置等功能。

## 认证方式

API使用Django的基础认证或Token认证。

### 获取Token
```bash
POST /api/auth/token/
Content-Type: application/json

{
    "username": "your_username",
    "password": "your_password"
}
```

### 使用Token
```bash
Authorization: Token your-api-token
```

## 基础信息

- **Base URL**: `http://localhost:8000/api/`
- **Content-Type**: `application/json`
- **API版本**: v1

## 端点列表

### 1. 认证相关

#### 1.1 用户登录
```http
POST /api/auth/login/
```

**请求体**:
```json
{
    "username": "string",
    "password": "string"
}
```

**响应**:
```json
{
    "token": "string",
    "user_id": "integer",
    "username": "string"
}
```

#### 1.2 用户注册
```http
POST /api/auth/register/
```

**请求体**:
```json
{
    "username": "string",
    "email": "string",
    "password": "string",
    "password_confirm": "string"
}
```

### 2. 市场数据

#### 2.1 获取实时价格
```http
GET /api/market/prices/
```

**查询参数**:
- `symbols`: 交易对，逗号分隔 (如: BTCUSDT,ETHUSDT)
- `limit`: 返回数量限制 (默认: 10)

**响应**:
```json
{
    "data": [
        {
            "symbol": "BTCUSDT",
            "price": "67500.00",
            "change_24h": "2.5",
            "volume_24h": "1234567.89",
            "timestamp": "2024-01-01T12:00:00Z"
        }
    ],
    "count": 1
}
```

#### 2.2 获取K线数据
```http
GET /api/market/klines/
```

**查询参数**:
- `symbol`: 交易对 (必需)
- `interval`: 时间间隔 (1m, 5m, 15m, 1h, 4h, 1d)
- `limit`: 数据条数 (默认: 100, 最大: 1000)

**响应**:
```json
{
    "data": [
        {
            "timestamp": "2024-01-01T12:00:00Z",
            "open": "67000.00",
            "high": "67800.00", 
            "low": "66500.00",
            "close": "67500.00",
            "volume": "123.456"
        }
    ]
}
```

#### 2.3 获取技术指标
```http
GET /api/market/indicators/
```

**查询参数**:
- `symbol`: 交易对 (必需)
- `indicators`: 指标类型，逗号分隔 (rsi,macd,bb)
- `period`: 计算周期 (默认: 14)

**响应**:
```json
{
    "symbol": "BTCUSDT",
    "timestamp": "2024-01-01T12:00:00Z",
    "indicators": {
        "rsi": 65.5,
        "macd": {
            "macd": 120.5,
            "signal": 110.2,
            "histogram": 10.3
        },
        "bollinger_bands": {
            "upper": 68000.0,
            "middle": 67000.0,
            "lower": 66000.0
        }
    }
}
```

### 3. 交易决策

#### 3.1 获取决策列表
```http
GET /api/decisions/
```

**查询参数**:
- `status`: 决策状态 (pending, confirmed, rejected)
- `symbol`: 交易对过滤
- `page`: 页码 (默认: 1)
- `page_size`: 每页数量 (默认: 20)

**响应**:
```json
{
    "count": 100,
    "next": "http://localhost:8000/api/decisions/?page=2",
    "previous": null,
    "results": [
        {
            "id": "decision_123",
            "symbol": "BTCUSDT",
            "alert_type": "BREAKOUT",
            "timestamp": "2024-01-01T12:00:00Z",
            "status": "pending",
            "confidence": 0.85,
            "llm_advice": {
                "recommendation": "BUY",
                "entry_price": 67500.0,
                "stop_loss": 65000.0,
                "take_profit": 72000.0,
                "reasoning": "技术分析显示突破阻力位..."
            }
        }
    ]
}
```

#### 3.2 获取决策详情
```http
GET /api/decisions/{decision_id}/
```

**响应**:
```json
{
    "id": "decision_123",
    "symbol": "BTCUSDT",
    "alert_info": {
        "alert_type": "BREAKOUT",
        "trigger_condition": "价格突破67000阻力位",
        "confidence_score": 0.85
    },
    "market_analysis": {
        "rsi": 72.5,
        "macd_signal": "bullish",
        "volume_trend": "increasing",
        "support_levels": [65000, 63500],
        "resistance_levels": [70000, 72500]
    },
    "llm_advice": {
        "recommendation": "BUY",
        "confidence": 0.78,
        "entry_price": 67500.0,
        "stop_loss": 65000.0,
        "take_profit": 72000.0,
        "position_size": "2%",
        "reasoning": "详细分析理由...",
        "risk_assessment": "中等风险，建议严格止损",
        "holding_period": "3-7天"
    },
    "timestamp": "2024-01-01T12:00:00Z",
    "status": "pending"
}
```

#### 3.3 确认决策
```http
POST /api/decisions/{decision_id}/confirm/
```

**请求体**:
```json
{
    "action": "accept",  // accept, reject, modify
    "modified_params": {  // 仅当action为modify时需要
        "entry_price": 67000.0,
        "stop_loss": 64500.0,
        "position_size": "1.5%"
    },
    "notes": "用户备注信息"
}
```

**响应**:
```json
{
    "status": "success",
    "message": "决策已确认",
    "paper_trade_id": "trade_456"
}
```

### 4. 模拟交易

#### 4.1 获取交易列表
```http
GET /api/trades/
```

**查询参数**:
- `status`: 交易状态 (open, closed)
- `symbol`: 交易对过滤
- `start_date`: 开始日期 (YYYY-MM-DD)
- `end_date`: 结束日期 (YYYY-MM-DD)

**响应**:
```json
{
    "results": [
        {
            "id": "trade_456",
            "symbol": "BTCUSDT",
            "action": "BUY",
            "entry_price": "67500.00",
            "quantity": "0.0148",
            "stop_loss": "65000.00",
            "take_profit": "72000.00",
            "status": "open",
            "current_price": "68200.00",
            "unrealized_pnl": "10.36",
            "created_at": "2024-01-01T12:00:00Z"
        }
    ]
}
```

#### 4.2 获取交易详情
```http
GET /api/trades/{trade_id}/
```

#### 4.3 手动关闭交易
```http
POST /api/trades/{trade_id}/close/
```

**请求体**:
```json
{
    "exit_price": "69000.00",
    "reason": "manual_close"
}
```

#### 4.4 获取交易统计
```http
GET /api/trades/statistics/
```

**查询参数**:
- `period`: 统计周期 (7d, 30d, 90d, 1y)

**响应**:
```json
{
    "period": "30d",
    "total_trades": 25,
    "winning_trades": 18,
    "win_rate": 0.72,
    "total_pnl": "156.78",
    "avg_return": "6.27%",
    "max_drawdown": "-23.45",
    "sharpe_ratio": 1.85,
    "best_trade": {
        "symbol": "ETHUSDT",
        "pnl": "45.67",
        "return": "15.2%"
    }
}
```

### 5. 通知配置

#### 5.1 获取订阅配置
```http
GET /api/notifications/subscriptions/
```

**响应**:
```json
{
    "id": 1,
    "symbols": ["BTCUSDT", "ETHUSDT"],
    "alert_types": ["BREAKOUT", "SUPPORT_BREAK"],
    "confidence_threshold": 0.75,
    "notification_channels": ["web", "email"],
    "is_active": true,
    "created_at": "2024-01-01T12:00:00Z"
}
```

#### 5.2 更新订阅配置
```http
PUT /api/notifications/subscriptions/
```

**请求体**:
```json
{
    "symbols": ["BTCUSDT", "ETHUSDT", "BNBUSDT"],
    "alert_types": ["BREAKOUT", "RSI_DIVERGENCE"],
    "confidence_threshold": 0.8,
    "notification_channels": ["web", "email", "wechat"],
    "is_active": true
}
```

#### 5.3 获取通知历史
```http
GET /api/notifications/history/
```

**响应**:
```json
{
    "results": [
        {
            "id": 123,
            "type": "TRADING_ALERT",
            "title": "BTC突破提醒",
            "message": "BTCUSDT价格突破67000阻力位",
            "channels": ["web", "email"],
            "status": "sent",
            "created_at": "2024-01-01T12:00:00Z"
        }
    ]
}
```

## WebSocket API

### 连接地址
```
ws://localhost:8000/ws/realtime/
```

### 认证
```json
{
    "type": "auth",
    "token": "your-api-token"
}
```

### 订阅市场数据
```json
{
    "type": "subscribe",
    "channel": "market_data",
    "symbols": ["BTCUSDT", "ETHUSDT"]
}
```

### 接收数据格式
```json
{
    "type": "market_data",
    "symbol": "BTCUSDT",
    "price": "67500.00",
    "change": "2.5%",
    "timestamp": "2024-01-01T12:00:00Z"
}
```

## 错误处理

### 标准错误响应
```json
{
    "error": {
        "code": "INVALID_REQUEST",
        "message": "请求参数无效",
        "details": {
            "field": "symbol",
            "issue": "交易对格式不正确"
        }
    }
}
```

### 错误代码
- `AUTHENTICATION_FAILED`: 认证失败
- `PERMISSION_DENIED`: 权限不足
- `INVALID_REQUEST`: 请求参数无效
- `NOT_FOUND`: 资源不存在
- `RATE_LIMIT_EXCEEDED`: 请求频率超限
- `INTERNAL_ERROR`: 服务器内部错误

## 限流规则

- **默认限制**: 100请求/小时/用户
- **认证用户**: 1000请求/小时
- **VIP用户**: 5000请求/小时

## SDK示例

### Python SDK
```python
import requests

class BitExAPI:
    def __init__(self, api_key, base_url='http://localhost:8000/api/'):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Token {api_key}',
            'Content-Type': 'application/json'
        })
    
    def get_prices(self, symbols=None):
        params = {'symbols': ','.join(symbols)} if symbols else {}
        return self.session.get(f'{self.base_url}market/prices/', params=params).json()
    
    def get_decisions(self, status='pending'):
        return self.session.get(f'{self.base_url}decisions/', params={'status': status}).json()
    
    def confirm_decision(self, decision_id, action='accept'):
        data = {'action': action}
        return self.session.post(f'{self.base_url}decisions/{decision_id}/confirm/', json=data).json()

# 使用示例
api = BitExAPI('your-api-token')
prices = api.get_prices(['BTCUSDT', 'ETHUSDT'])
decisions = api.get_decisions()
```

### JavaScript SDK
```javascript
class BitExAPI {
    constructor(apiKey, baseUrl = 'http://localhost:8000/api/') {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
    }

    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const config = {
            headers: {
                'Authorization': `Token ${this.apiKey}`,
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };
        
        const response = await fetch(url, config);
        return response.json();
    }

    async getPrices(symbols = []) {
        const params = symbols.length ? `?symbols=${symbols.join(',')}` : '';
        return this.request(`market/prices/${params}`);
    }

    async confirmDecision(decisionId, action = 'accept') {
        return this.request(`decisions/${decisionId}/confirm/`, {
            method: 'POST',
            body: JSON.stringify({ action })
        });
    }
}

// 使用示例
const api = new BitExAPI('your-api-token');
const prices = await api.getPrices(['BTCUSDT', 'ETHUSDT']);
```

## 更新日志

- **v1.0.0** (2024-01-01): 初始版本发布
- **v1.1.0** (待发布): 增加WebSocket支持
- **v1.2.0** (待发布): 增加批量操作接口