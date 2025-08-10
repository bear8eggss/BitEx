# BitEx - 智能交易提醒助手

一个基于AI的加密货币交易决策辅助系统，通过实时市场监控、LLM智能分析和模拟交易，帮助用户做出更明智的交易决策。

## 🎯 项目特色

- **🤖 AI驱动决策**: 集成OpenAI GPT模型，提供专业级交易分析
- **📊 实时市场监控**: 24/7监控币安市场数据，智能识别交易机会
- **🛡️ 零风险验证**: 通过模拟交易验证策略，确保安全
- **👤 人工最终确认**: 所有交易决策由用户最终确认
- **📈 个性化订阅**: 基于用户偏好的智能提醒系统
- **📱 多渠道通知**: Web、邮件、微信等多种通知方式

## 📋 系统架构

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   用户订阅管理   │────►│   市场数据监控   │────►│   模式识别引擎   │
│   (个性化配置)   │     │  (实时WebSocket) │     │   (技术分析)     │
└─────────────────┘     └─────────────────┘     └─────────┬───────┘
                                                          │
┌─────────────────┐     ┌─────────────────┐     ┌─────────▼───────┐
│   通知推送系统   │◄────│   决策确认界面   │◄────│   LLM分析助手   │
│ (微信/邮件/Web) │     │   (人工review)   │     │   (智能建议)     │
└─────────────────┘     └─────────┬───────┘     └─────────────────┘
                                  │
                        ┌─────────▼───────┐
                        │   模拟交易系统   │
                        │   (Paper Trading)│
                        └─────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Django 5.2
- Redis 7.0+
- PostgreSQL 15+ (可选)
- Node.js 18+ (用于前端构建)

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/your-username/BitEx.git
cd BitEx
```

2. **创建虚拟环境**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **环境配置**
```bash
cp .env.example .env
# 编辑 .env 文件，配置API密钥
```

5. **数据库迁移**
```bash
python manage.py migrate
python manage.py createsuperuser
```

6. **启动服务**
```bash
# 启动Django开发服务器
python manage.py runserver

# 启动Celery后台任务 (新终端)
celery -A config worker -l info

# 启动Redis (新终端)
redis-server
```

## 📚 项目结构

```
BitEx/
├── README.md                   # 项目说明文档
├── requirements.txt            # Python依赖
├── docker-compose.yml         # Docker部署配置
├── .env.example              # 环境变量模板
├── manage.py                 # Django管理脚本
├── config/                   # 项目配置
│   ├── __init__.py
│   ├── settings.py          # Django配置
│   ├── urls.py             # 根URL配置
│   └── wsgi.py             # WSGI配置
├── apps/                    # 应用目录
│   ├── core/               # 核心应用
│   ├── market/             # 市场数据模块
│   ├── analysis/           # LLM分析模块
│   ├── trading/            # 交易管理模块
│   ├── notifications/      # 通知系统
│   └── dashboard/          # Web界面
├── shared/                 # 共享组件
│   ├── __init__.py
│   ├── models.py          # 公共数据模型
│   ├── utils.py           # 工具函数
│   └── redis_client.py    # Redis客户端
├── templates/             # Django模板
├── static/               # 静态文件
├── docs/                # 项目文档
├── tests/               # 测试代码
└── scripts/            # 部署脚本
```

## 🔧 功能模块

### 1. 市场数据监控 (`apps/market/`)
- 币安WebSocket实时数据流
- 技术指标计算 (RSI, MACD, 布林带)
- 支撑阻力位识别
- 异常波动检测

### 2. LLM决策助手 (`apps/analysis/`)
- OpenAI GPT集成
- 市场数据综合分析
- 智能交易建议生成
- 风险评估和仓位建议

### 3. 模拟交易系统 (`apps/trading/`)
- 虚拟交易执行
- 止损止盈监控
- 交易记录管理
- 绩效分析统计

### 4. 通知系统 (`apps/notifications/`)
- 实时Web推送
- 邮件通知
- 微信推送 (可选)
- 自定义提醒规则

### 5. Web界面 (`apps/dashboard/`)
- 实时市场监控仪表板
- 交易决策确认界面
- 历史记录查看
- 个人偏好设置

## 🔑 配置说明

### 环境变量 (.env)
```bash
# Django配置
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# 数据库配置
DATABASE_URL=sqlite:///db.sqlite3
# DATABASE_URL=postgresql://user:password@localhost:5432/bitex

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 币安API配置
BINANCE_API_KEY=your-binance-api-key
BINANCE_SECRET_KEY=your-binance-secret-key

# OpenAI API配置
OPENAI_API_KEY=your-openai-api-key

# 通知配置
EMAIL_HOST=smtp.gmail.com
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-email-password
```

## 🐳 Docker部署

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

## 📊 使用指南

### 1. 配置订阅
1. 登录Web界面
2. 进入"订阅设置"页面
3. 选择监控的交易对和提醒类型
4. 设置置信度阈值和通知方式

### 2. 查看提醒
1. 系统检测到交易机会时会发送通知
2. 在Web界面查看详细分析报告
3. 查看LLM生成的交易建议和理由

### 3. 确认决策
1. 根据分析报告做出决策
2. 选择"接受"、"拒绝"或"修改"建议
3. 系统自动创建模拟交易记录

### 4. 跟踪结果
1. 在"交易记录"页面查看所有模拟交易
2. 查看盈亏统计和策略表现
3. 基于结果优化交易策略

## 🧪 测试

```bash
# 运行所有测试
python manage.py test

# 运行特定应用测试
python manage.py test apps.market

# 代码覆盖率测试
coverage run --source='.' manage.py test
coverage report
```

## 📈 监控和日志

### 应用监控
- Django日志: `logs/django.log`
- Celery日志: `logs/celery.log`
- 交易日志: `logs/trading.log`

### 性能指标
- 提醒响应时间
- LLM分析准确率
- 模拟交易成功率
- 系统可用性

## 🤝 贡献指南

1. Fork本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙋‍♂️ 支持

如果您有任何问题或建议：

- 📧 邮件: support@bitex.com
- 🐛 问题反馈: [GitHub Issues](https://github.com/your-username/BitEx/issues)
- 📚 文档: [项目文档](docs/)

## ⚠️ 免责声明

本系统仅用于教育和研究目的。加密货币交易具有高风险，请务必：

1. 充分了解市场风险
2. 仅投资您能承受损失的资金
3. 在实盘交易前充分测试策略
4. 本系统的建议不构成投资建议

## 🔄 更新日志

查看 [CHANGELOG.md](CHANGELOG.md) 了解版本更新历史。

---

**免责声明**: 本项目仅供学习和研究使用，不构成任何投资建议。请谨慎投资，风险自负。