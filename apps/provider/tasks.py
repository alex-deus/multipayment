import logging

from celery import shared_task

from apps.common.utils import get_object_or_none
from apps.merchant.models import MerchantProvider

__all__ = ["check_callback_signature"]

logger = logging.getLogger("celery.tasks")


@shared_task(bind=True)
def check_callback_signature(self, merchant_provider_id: int, signature_hex: str, body: bytes) -> bool:
    merchant_provider: MerchantProvider | None = get_object_or_none(MerchantProvider, pk=merchant_provider_id)
    if not merchant_provider:
        raise MerchantProvider.DoesNotExist(f"{merchant_provider_id=} was not found at check_callback_signature")

    if_verify = merchant_provider.provider.klass.check_callback_signature(merchant_provider.config, signature_hex, body)

    return if_verify
