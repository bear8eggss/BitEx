"""
Celery configuration for BitEx project.
"""
import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('bitex')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat Configuration
app.conf.beat_schedule = {
    'monitor-market-data': {
        'task': 'apps.market.tasks.monitor_market_data',
        'schedule': 30.0,  # Run every 30 seconds
    },
    'check-trading-signals': {
        'task': 'apps.analysis.tasks.check_trading_signals',
        'schedule': 60.0,  # Run every minute
    },
    'update-paper-trades': {
        'task': 'apps.trading.tasks.update_paper_trades',
        'schedule': 10.0,  # Run every 10 seconds
    },
    'cleanup-old-data': {
        'task': 'apps.core.tasks.cleanup_old_data',
        'schedule': 3600.0,  # Run every hour
    },
}

app.conf.timezone = 'Asia/Shanghai'

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')