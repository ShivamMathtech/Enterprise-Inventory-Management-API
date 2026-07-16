from celery import Celery
from app.core.config import get_settings
settings=get_settings()
celery_app=Celery('inventory',broker=settings.redis_url or 'memory://',backend=settings.redis_url or 'cache+memory://')
@celery_app.task
def inventory_health_task(): return {'status':'ok'}
