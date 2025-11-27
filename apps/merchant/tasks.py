import logging
from typing import Optional

from celery import shared_task

from apps.common.utils import get_object_or_none
from apps.merchant.models import MerchantProvider

logger = logging.getLogger("celery.tasks")


@shared_task(bind=True)
def get_balance(self, pk: int) -> list[dict]:
    instance: Optional[MerchantProvider] = get_object_or_none(MerchantProvider, pk=pk)
    if not instance:
        raise MerchantProvider.DoesNotExist(f"{pk=} was not found at get_balance")

    return instance.provider.klass.get_balance(instance)
