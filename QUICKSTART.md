# BitEx 快速启动指南

## 🚀 快速开始

### 1. 环境准备

确保你的系统已安装：
- Python 3.9+
- Git
- Docker & Docker Compose (可选)

### 2. 项目设置

```bash
# 克隆项目 (需要先在GitHub上创建仓库)
git clone https://github.com/your-username/BitEx.git
cd BitEx

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
# 复制环境配置文件
cp .env.example .env

# 编辑 .env 文件，设置以下重要配置：
```

**必须配置的环境变量：**
```bash
# 币安API (申请测试网API密钥)
BINANCE_API_KEY=your-binance-api-key
BINANCE_SECRET_KEY=your-binance-secret-key
BINANCE_TESTNET=True

# OpenAI API
OPENAI_API_KEY=your-openai-api-key

# Django密钥 (生产环境必须修改)
SECRET_KEY=your-secret-key-here
```

### 4. 初始化数据库

```bash
# 运行数据库迁移
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 加载初始数据
python manage.py shell -c "
from apps.core.models import TradingSymbol
TradingSymbol.objects.create(symbol='BTCUSDT', base_asset='BTC', quote_asset='USDT')
TradingSymbol.objects.create(symbol='ETHUSDT', base_asset='ETH', quote_asset='USDT')
TradingSymbol.objects.create(symbol='BNBUSDT', base_asset='BNB', quote_asset='USDT')
print('初始交易对已创建')
"
```

### 5. 启动服务

#### 方法一：传统启动
```bash
# 启动Redis (需要另外安装)
redis-server

# 启动Django开发服务器
python manage.py runserver

# 启动Celery Worker (新终端)
celery -A config worker -l info

# 启动Celery Beat (新终端)
celery -A config beat -l info
```

#### 方法二：Docker启动 (推荐)
```bash
# 开发环境
docker-compose -f docker-compose.dev.yml up

# 生产环境
docker-compose up -d
```

### 6. 访问应用

- **Web界面**: http://localhost:8000
- **管理后台**: http://localhost:8000/admin
- **API文档**: http://localhost:8000/api
- **Celery监控**: http://localhost:5555 (仅生产环境)

### 7. 测试功能

1. **登录管理后台**
   - 使用创建的超级用户账号登录
   - 检查交易对是否已创建

2. **检查市场数据**
   - 访问仪表板查看市场数据
   - 确认Binance API连接正常

3. **测试AI分析**
   - 等待系统自动生成市场提醒
   - 查看AI生成的交易建议

## 🔧 开发指南

### 项目结构说明
```
BitEx/
├── apps/                   # 应用目录
│   ├── core/              # 核心模型和功能
│   ├── market/            # 市场数据处理
│   ├── analysis/          # AI分析模块  
│   ├── trading/           # 交易管理
│   ├── notifications/     # 通知系统
│   └── dashboard/         # Web界面
├── config/                # 项目配置
├── templates/             # HTML模板
├── static/               # 静态文件
└── docs/                 # 项目文档
```

### 常用命令

```bash
# 创建新的迁移文件
python manage.py makemigrations

# 运行测试
python manage.py test

# 收集静态文件
python manage.py collectstatic

# 进入Django shell
python manage.py shell

# 查看Celery任务状态
celery -A config inspect active
```

### 开发工具

```bash
# 代码格式化
black .

# 代码检查
flake8

# 测试覆盖率
coverage run --source='.' manage.py test
coverage report
```

## 📊 监控和日志

### 日志文件位置
- Django日志: `logs/django.log`
- 交易日志: `logs/trading.log`
- Celery日志: 控制台输出

### 监控指标
- 系统运行状态
- API调用频率
- 交易信号准确率
- 用户活跃度

## 🔒 安全注意事项

1. **API密钥安全**
   - 永远不要将真实API密钥提交到版本控制
   - 使用测试网进行开发
   - 生产环境使用环境变量

2. **权限控制**
   - 币安API仅开启必要权限
   - 禁用提现权限
   - 设置IP白名单

3. **数据保护**
   - 定期备份数据库
   - 加密敏感信息
   - 使用HTTPS

## 🚨 故障排除

### 常见问题

1. **Binance API连接失败**
   ```bash
   # 检查API密钥是否正确
   # 检查网络连接
   # 确认API权限设置
   ```

2. **OpenAI API调用失败**
   ```bash
   # 检查API密钥和余额
   # 检查请求频率限制
   ```

3. **Celery任务不执行**
   ```bash
   # 检查Redis连接
   # 重启Celery worker
   celery -A config worker -l info
   ```

4. **数据库连接问题**
   ```bash
   # 检查数据库配置
   # 运行数据库迁移
   python manage.py migrate
   ```

## 📚 更多资源

- [完整API文档](docs/API_GUIDE.md)
- [系统架构文档](docs/ARCHITECTURE.md)
- [部署指南](scripts/deploy.sh)
- [更新日志](CHANGELOG.md)

## 🤝 获取帮助

如果遇到问题：

1. 查看日志文件获取详细错误信息
2. 检查环境配置是否正确
3. 查看GitHub Issues中是否有相似问题
4. 创建新的Issue描述问题

---

**开始你的智能交易之旅吧！** 🎯