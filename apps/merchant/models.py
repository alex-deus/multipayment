from uuid import uuid4

from django.db import models
from django.template.defaultfilters import truncatechars

from apps.common.models import BaseCreatedUpdated

__all__ = ["Merchant", "MerchantProvider"]


class Merchant(BaseCreatedUpdated):
    name = models.CharField(max_length=128, unique=True)
    uuid = models.UUIDField(default=uuid4, unique=True)
    secret = models.UUIDField(default=uuid4, unique=True)

    is_active = models.BooleanField(default=True)
    can_use_project = models.BooleanField(default=False)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return truncatechars(self.name, 32)

    class Meta:
        app_label = "merchant"
        verbose_name = "мерчанта"
        verbose_name_plural = "Мерчанты"


class MerchantProvider(models.Model):
    merchant = models.ForeignKey("Merchant", models.CASCADE, related_name="providers")
    provider = models.ForeignKey("provider.Provider", models.CASCADE)
    config = models.JSONField(default=dict, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.merchant} {self.provider}"

    class Meta:
        app_label = "merchant"
        unique_together = ["merchant", "provider"]
