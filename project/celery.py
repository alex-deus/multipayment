import os
from datetime import timedelta

from celery import Celery

from django.apps import apps

__all__ = ["app"]

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")

app = Celery("project", namespace="CELERY")
app.config_from_object("django.conf:settings")
app.conf.timezone = "UTC"
app.autodiscover_tasks(lambda: [cfg.name for cfg in apps.get_app_configs()])
app.conf.beat_schedule = {
    "mark_orders_as_expired": {
        "task": "apps.order.tasks.mark_as_expired",
        "schedule": timedelta(seconds=3),
    },
    "send_callbacks": {
        "task": "apps.order.tasks.send_callbacks",
        "schedule": timedelta(seconds=10),
    },
}
