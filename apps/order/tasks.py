import logging
import traceback
from typing import Optional
from uuid import UUID

import requests
from celery import shared_task

from django.db import transaction
from django.utils import timezone

from apps.api.merchant.serializers import OrderCreateListRetrieveSerializer
from apps.common.utils import get_object_or_none, make_signature
from apps.order.models import Order, OrderLog

__all__ = ["create_order", "send_order_callback"]

logger = logging.getLogger("celery.tasks")


@shared_task(ignore_result=True)
def make_order_expired() -> None:
    Order.objects.filter(status__in=Order.STATUSES_NOT_TERMINATED, expired__lt=timezone.now()).update(
        status=Order.STATUS.EXPIRED
    )


@shared_task(bind=True, ignore_result=True)
def create_order(self, pk: UUID) -> None:
    instance: Optional[Order] = get_object_or_none(Order, pk=pk)
    if not instance:
        raise Order.DoesNotExist(f"{pk=} was not found at apply_order")

    STATUSES_TERMINATED = Order.STATUSES_TERMINATED.copy()
    STATUSES_TERMINATED.remove(Order.STATUS.FAILED)
    if instance.status in STATUSES_TERMINATED:
        return

    instance.failed = None
    instance.status = Order.STATUS.PENDING
    instance.save()

    OrderLog.objects.create(order=instance, status=OrderLog.STATUS.NOTICE, title="Начало отправки провайдеру")

    try:
        instance.direction.provider.klass.create_order(instance)
    except Exception as e:
        OrderLog.objects.create(
            order=instance,
            status=OrderLog.STATUS.FAILED,
            title="Ошибка при создании ордера",
            data={"trace": traceback.format_exc()},
        )

        instance.direction = instance.select_direction()
        if instance.direction:
            transaction.on_commit(lambda: self.retry(exc=e))
        else:
            instance.status = Order.STATUS.NO_DIRECTIONS
            instance.save()

        transaction.on_commit(lambda: send_order_callback.apply_async(args=[instance.pk]))


@shared_task(bind=True, ignore_result=True, max_retries=3, retry_backoff=True)
def send_order_callback(self, _, order_id: UUID) -> None:
    instance: Optional[Order] = get_object_or_none(Order, pk=order_id)
    if not instance:
        raise Order.DoesNotExist(f"{order_id=} was not found at send_requisites")

    if not instance.callback_url:
        return

    OrderLog.objects.create(order=instance, status=OrderLog.STATUS.NOTICE, title="Начало отправки callback мерчанту")

    serializer = OrderCreateListRetrieveSerializer(instance=instance)

    signature = make_signature(serializer.data)
    headers = {"Signature": signature}

    log_data = {
        "request": {
            "headers": headers,
            "data": serializer.data,
        }
    }
    try:
        response = requests.post(instance.callback_url, data=serializer.data, headers=headers)  # nosec: B113

        log_status = OrderLog.STATUS.SUCCESS if response.ok else OrderLog.STATUS.FAILED
        log_title = f"Callback {'успешно отправлен' if response.ok else 'отправлен с ошибкой'}"
        log_data.update(
            {
                "response": {
                    "status": response.status_code,
                    "elapsed": response.elapsed.microseconds,
                    "text": response.text,
                }
            }
        )
        OrderLog.objects.create(order=instance, status=log_status, title=log_title, data=log_data)
    except Exception as e:
        log_data.update({"trace": traceback.format_exc()})
        OrderLog.objects.create(
            order=instance, status=OrderLog.STATUS.FAILED, title="Ошибка отправлен с ошибкой", data=log_data
        )

        self.request.retries += 1
        if self.request.retries < self.max_retries:
            self.retry(exc=e, countdown=3**self.request.retries)
