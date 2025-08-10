from django.apps import AppConfig


class MarketConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.market'
    verbose_name = '市场数据'
    
    def ready(self):
        # Import signal handlers
        import apps.market.signals