from uuid import uuid4

from django.db import models

from apps.common.models import BaseCreated, BaseCreatedUpdated

__all__ = ["Payout", "PayoutLog"]


class Payout(BaseCreatedUpdated):
    class STATUS(models.TextChoices):
        CREATED = "created", "Created"
        IN_PROGRESS = "in_progress", "In Progress"
        NOT_ENOUGH_BALANCE = "not_enough_balance", "Not enough balance"
        NEED_PAY = "need_pay", "Need pay"
        FAILED = "failed", "Failed"
        SUCCESS = "success", "Success"

    id = models.UUIDField(primary_key=True, default=uuid4)
    merchant = models.ForeignKey("merchant.Merchant", models.CASCADE)
    project = models.ForeignKey("provider.Provider", models.CASCADE, verbose_name="Provider")
    service = models.ForeignKey("common.Service", models.CASCADE)
    currency = models.ForeignKey("common.Currency", models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.JSONField(default=dict, blank=True, null=True)
    merchant_external_id = models.CharField(max_length=256)

    status = models.CharField(max_length=32, choices=STATUS.choices, default=STATUS.CREATED)

    provider_external_id = models.CharField(max_length=256, blank=True, null=True)
    callback_url = models.URLField(max_length=256, blank=True, null=True)

    class Meta:
        app_label = "payout"
        ordering = ["-created"]
        unique_together = ["merchant", "merchant_external_id"]
        verbose_name = "выплату"
        verbose_name_plural = "Выплаты"


class PayoutLog(BaseCreated):
    class STATUS(models.TextChoices):
        SUCCESS = "success", "Success"
        NOTICE = "notice", "Notice"
        WARN = "warn", "Warn"
        FAILED = "failed", "Failed"

    payout = models.ForeignKey("Payout", models.CASCADE, related_name="logs")
    status = models.CharField(max_length=16, choices=STATUS.choices)
    title = models.CharField(max_length=256)
    data = models.JSONField(default=dict)

    def __str__(self) -> str:
        return f"ID={self.pk}"

    class Meta:
        app_label = "payout"
        ordering = ["-created"]
