# BitEx 系统架构文档

## 架构概述

BitEx是一个基于Django的智能交易提醒助手，采用模块化设计，支持实时数据处理、AI决策分析和模拟交易。

## 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        BitEx System                             │
├─────────────────────────────────────────────────────────────────┤
│                      Web Layer (Django)                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Dashboard     │  │  Notifications  │  │    Trading      │ │
│  │   (Web UI)      │  │   (Alerts)      │  │  (Paper Trade)  │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                     Business Layer                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │     Market      │  │    Analysis     │  │      Core       │ │
│  │  (Data Monitor) │  │  (LLM Assistant)│  │   (Models)      │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                    Infrastructure Layer                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │     Redis       │  │   PostgreSQL    │  │     Celery      │ │
│  │   (Cache/MQ)    │  │   (Database)    │  │  (Background)   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                     External Services                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Binance API    │  │   OpenAI API    │  │   Email/WeChat  │ │
│  │  (Market Data)  │  │  (AI Analysis)  │  │  (Notifications)│ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 核心组件

### 1. Web层 (Django Apps)

#### apps/dashboard/ - Web用户界面
- 实时数据监控仪表板
- 交易决策确认界面  
- 个人设置和历史记录
- REST API端点

#### apps/notifications/ - 通知系统
- 多渠道通知服务 (Web/Email/微信)
- 实时推送 (WebSocket/SSE)
- 通知规则配置
- 消息模板管理

#### apps/trading/ - 交易管理
- 模拟交易执行
- 止损止盈监控
- 交易记录管理
- 绩效统计分析

### 2. 业务层 (Business Logic)

#### apps/market/ - 市场数据
- 币安WebSocket连接
- 实时价格数据流处理
- 技术指标计算 (RSI, MACD等)
- 市场模式识别

#### apps/analysis/ - AI分析
- OpenAI GPT集成
- 市场数据综合分析
- 交易建议生成
- 风险评估模型

#### apps/core/ - 核心模型
- 数据模型定义
- 业务逻辑封装
- 工具函数库
- 配置管理

### 3. 基础设施层

#### Redis
- **用途**: 缓存、消息队列、会话存储
- **数据库分配**:
  - DB0: 默认缓存
  - DB1: 市场数据缓存  
  - DB2: 会话数据
  - DB3: Celery消息队列

#### PostgreSQL/SQLite
- **用途**: 持久化数据存储
- **主要表**:
  - 用户配置和订阅
  - 决策记录和交易历史
  - 系统日志和统计

#### Celery
- **用途**: 后台任务处理
- **任务类型**:
  - 市场数据监控
  - LLM分析请求
  - 通知发送
  - 定时统计任务

## 数据流架构

### 1. 市场数据流
```
Binance WebSocket → Market Monitor → Redis Cache → Pattern Detection → Alert Generation
```

### 2. 决策分析流
```
Market Alert → LLM Analysis → Decision Record → User Notification → User Confirmation
```

### 3. 交易执行流
```
User Decision → Paper Trade Creation → Real-time Monitoring → P&L Update → Result Notification
```

## 技术选型

### 后端技术栈
- **Web框架**: Django 5.2 + Django REST Framework
- **异步处理**: Celery + Redis
- **实时通信**: Django Channels + WebSocket
- **数据处理**: pandas + numpy
- **AI集成**: OpenAI API

### 前端技术栈
- **UI框架**: Django Templates + Bootstrap 5
- **图表库**: Chart.js / ECharts
- **实时更新**: Server-Sent Events
- **状态管理**: 原生JavaScript + HTMX

### 基础设施
- **数据库**: PostgreSQL (生产) / SQLite (开发)
- **缓存**: Redis 7.0
- **消息队列**: Redis + Celery
- **容器化**: Docker + Docker Compose

## 安全架构

### 1. API安全
- API密钥加密存储
- 请求签名验证
- 速率限制控制
- IP白名单限制

### 2. 数据安全
- 敏感数据加密
- HTTPS强制传输
- 数据库连接加密
- 定期备份机制

### 3. 权限控制
- Django用户认证
- 基于角色的权限
- API访问令牌
- 审计日志记录

## 性能优化

### 1. 缓存策略
- Redis多级缓存
- 查询结果缓存
- 静态文件CDN
- 数据库查询优化

### 2. 异步处理
- Celery任务队列
- WebSocket异步通信
- 非阻塞I/O操作
- 批量数据处理

### 3. 监控指标
- 响应时间监控
- 错误率统计
- 资源使用监控
- 业务指标跟踪

## 扩展性设计

### 1. 水平扩展
- 无状态应用设计
- 负载均衡支持
- 数据库读写分离
- 微服务拆分准备

### 2. 功能扩展
- 插件化策略引擎
- 多交易所支持
- 自定义指标开发
- 第三方服务集成

## 部署架构

### 开发环境
```
Local Machine
├── Django Dev Server (8000)
├── Redis (6379)
├── Celery Worker
└── SQLite Database
```

### 生产环境
```
Load Balancer
├── Web Server 1 (Django + Gunicorn)
├── Web Server 2 (Django + Gunicorn)
├── Background Workers (Celery)
├── Redis Cluster
├── PostgreSQL Master/Slave
└── File Storage (Static Files)
```

## 监控和运维

### 1. 应用监控
- Django日志记录
- Celery任务监控
- 错误追踪 (Sentry)
- 性能分析 (APM)

### 2. 基础设施监控
- 服务器资源监控
- 数据库性能监控  
- Redis状态监控
- 网络连接监控

### 3. 业务监控
- 交易信号准确率
- 用户活跃度统计
- 系统可用性监控
- 收益表现跟踪

## 开发规范

### 1. 代码规范
- PEP 8 Python代码规范
- Django最佳实践
- 类型提示 (Type Hints)
- 文档字符串规范

### 2. 测试策略
- 单元测试 (pytest)
- 集成测试
- 性能测试
- 安全测试

### 3. 版本控制
- Git工作流
- 分支策略
- 代码审查
- 持续集成/部署