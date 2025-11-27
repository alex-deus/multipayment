import logging
import traceback

import requests
from celery import shared_task

from django.db import transaction
from django.utils import timezone

from apps.api.merchant.serializers import PayoutCreateListRetrieveSerializer
from apps.common.utils import get_object_or_none, make_signature
from apps.payout.models import Payout, PayoutLog

__all__ = ["make_withdrawal", "send_payout_callback"]

logger = logging.getLogger("celery.tasks")


@shared_task(bind=True, ignore_result=True, max_retries=3, retry_backoff=True)
def make_withdrawal(self, payout_pk: str) -> None:
    instance: Payout | None = get_object_or_none(Payout, pk=payout_pk)
    if not instance:
        raise Payout.DoesNotExist(f"{payout_pk=} does not exist")

    if self.request.retries == 0:
        instance.status = Payout.STATUS.IN_PROGRESS
        instance.save()

    PayoutLog.objects.create(payout=instance, status=PayoutLog.STATUS.NOTICE, title="Начало отправки провайдеру")

    try:
        with transaction.atomic():
            transaction.on_commit(instance.project.klass.make_withdrawal(instance))
    except Exception as e:
        self.request.retries += 1
        if self.request.retries == self.max_retries:
            instance.status = Payout.STATUS.FAILED
            instance.failed = timezone.now()
            instance.save()
        else:
            self.retry(exc=e, countdown=3**self.request.retries)


@shared_task(bind=True, ignore_result=True, max_retries=3, retry_backoff=True)
def send_payout_callback(self, _, payout_pk: str) -> None:
    instance: Payout | None = get_object_or_none(Payout, pk=payout_pk)
    if not instance:
        raise Payout.DoesNotExist(f"{payout_pk=} does not exist")

    if self.request.retries == 0:
        instance.status = Payout.STATUS.IN_PROGRESS
        instance.save()

    PayoutLog.objects.create(payout=instance, status=PayoutLog.STATUS.NOTICE, title="Начало отправки провайдеру")

    if not instance.callback_url:
        return

    PayoutLog.objects.create(payout=instance, status=PayoutLog.STATUS.NOTICE, title="Начало отправки callback мерчанту")

    serializer = PayoutCreateListRetrieveSerializer(instance=instance)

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

        log_status = PayoutLog.STATUS.SUCCESS if response.ok else PayoutLog.STATUS.FAILED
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
        PayoutLog.objects.create(payout=instance, status=log_status, title=log_title, data=log_data)
    except Exception as e:
        log_data.update({"trace": traceback.format_exc()})
        PayoutLog.objects.create(
            payout=instance, status=PayoutLog.STATUS.FAILED, title="Ошибка отправлен с ошибкой", data=log_data
        )

        self.request.retries += 1
        if self.request.retries < self.max_retries:
            self.retry(exc=e, countdown=3**self.request.retries)
