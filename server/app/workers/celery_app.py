from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "finops_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.sync_tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    beat_schedule={
        "scheduled-cloud-cost-sync": {
            "task": "app.workers.sync_tasks.sync_all_accounts_task",
            "schedule": 60 * 60 * 6,
        }
    },
)
