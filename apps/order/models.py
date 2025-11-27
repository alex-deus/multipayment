from uuid import uuid4

from solo.models import SingletonModel

from django.db import models
from django.db.models import QuerySet

from apps.common.models import BaseCreated, BaseCreatedUpdated

__all__ = ["Config", "Direction", "Order", "OrderDirection", "Callback", "OrderLog"]

from apps.merchant.models import MerchantProvider


class Config(SingletonModel):
    callback_timeout = models.DecimalField(max_digits=5, decimal_places=2, default=5.0)
    callback_max_count = models.PositiveSmallIntegerField(default=3)
    callback_public_key_base64 = models.TextField()
    callback_private_key_base64 = models.TextField()

    def __str__(self) -> str:
        return "Order Config"

    class Meta:
        app_label = "order"
        verbose_name = "Конфиг"
        verbose_name_plural = "конфиг"


class Direction(models.Model):
    provider = models.ForeignKey("provider.Provider", on_delete=models.CASCADE)
    service = models.ForeignKey("common.Service", models.CASCADE)
    currency = models.ForeignKey("common.Currency", models.CASCADE)
    min_amount = models.PositiveIntegerField()
    max_amount = models.PositiveIntegerField()

    is_active = models.BooleanField(default=True)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.provider} {self.service} {self.currency}"

    class Meta:
        app_label = "order"
        unique_together = ["provider", "service", "currency"]
        verbose_name = "платежный путь"
        verbose_name_plural = "Платежные пути"


class Order(BaseCreatedUpdated):
    class STATUS(models.TextChoices):
        CREATED = "created", "Created"
        PENDING = "pending", "Pending"
        NEED_PAY = "need_pay", "Need pay"
        PAYED = "payed", "Payed"
        RECALCULATED = "recalculated", "Recalculated"
        NO_DIRECTIONS = "no_directions", "No directions"
        FAILED = "failed", "Failed"
        EXPIRED = "expired", "Expired"

    STATUSES_NOT_TERMINATED = [STATUS.CREATED, STATUS.PAYED, STATUS.NEED_PAY]
    STATUSES_TERMINATED = [STATUS.PAYED, STATUS.RECALCULATED, STATUS.NO_DIRECTIONS, STATUS.FAILED, STATUS.EXPIRED]

    id = models.UUIDField(default=uuid4, primary_key=True)
    status = models.CharField(choices=STATUS.choices, default=STATUS.CREATED)
    merchant = models.ForeignKey("merchant.Merchant", models.CASCADE)
    direction = models.ForeignKey("Direction", models.CASCADE, blank=True, null=True)

    merchant_external_id = models.CharField(max_length=128, verbose_name="Merchant ID")
    service = models.ForeignKey("common.Service", models.CASCADE)
    currency = models.ForeignKey("common.Currency", models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    project = models.ForeignKey("provider.Provider", models.CASCADE, blank=True, null=True)
    callback_url = models.URLField(max_length=512, blank=True, null=True)
    redirect_url_success = models.URLField(max_length=512, blank=True, null=True)
    redirect_url_failed = models.URLField(max_length=512, blank=True, null=True)

    callback_is_sent = models.BooleanField(default=False)
    callback_count = models.PositiveSmallIntegerField(default=0)
    callback_next_sending = models.DateTimeField(blank=True, null=True)

    provider_external_id = models.CharField(max_length=256, verbose_name="Provider ID", blank=True, null=True)
    recalculated_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    requisites = models.JSONField(default=dict, blank=True, null=True)

    sent = models.DateTimeField(blank=True, null=True)
    failed = models.DateTimeField(blank=True, null=True)
    expired = models.DateTimeField(blank=True, null=True)

    def __str__(self) -> str:
        return f"ID={self.pk}"

    class Meta:
        app_label = "order"
        ordering = ["-created"]
        unique_together = ["merchant", "merchant_external_id"]
        verbose_name = "ордера"
        verbose_name_plural = "Ордеры"

    def select_direction(self) -> Direction | None:
        params = {"is_active": True, "merchant": self.merchant}
        if self.merchant.can_use_project and self.project:
            params["provider__project"] = self.project

        providers: QuerySet[int] = MerchantProvider.objects.filter(**params).values_list("provider_id", flat=True)
        params = {
            "is_active": True,
            "currency": self.currency,
            "min_amount__lt": self.amount,
            "max_amount__gt": self.amount,
            "service__method": self.service.method,
            "service__is_active": True,
            "provider__in": providers,
        }

        used: QuerySet[int] = self.order_directions.values_list("direction", flat=True)

        instance: Direction | None = Direction.objects.filter(**params).exclude(pk__in=used).order_by("?").first()

        return instance


class OrderDirection(BaseCreated):
    order = models.ForeignKey("Order", models.CASCADE, related_name="order_directions")
    direction = models.ForeignKey("Direction", models.CASCADE)

    class Meta:
        app_label = "order"


class Callback(models.Model):
    class METHOD(models.IntegerChoices):
        POST = 1, "POST"

    order = models.ForeignKey("Order", models.CASCADE, related_name="callbacks")

    request_timeout = models.PositiveIntegerField()
    request_method = models.PositiveSmallIntegerField(choices=METHOD.choices)
    request_url = models.URLField(max_length=512)
    request_data = models.JSONField(default=dict)
    request_headers = models.JSONField(default=dict)

    response_data = models.TextField(max_length=2048)
    response_status_code = models.PositiveIntegerField(blank=True, null=True)
    response_elapsed = models.PositiveIntegerField(blank=True, null=True)
    error = models.TextField(max_length=2048, blank=True, null=True)

    created = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"ID={self.id}"

    class Meta:
        app_label = "order"
        ordering = ["-created"]
        verbose_name = "уведомление"
        verbose_name_plural = "Уведомления"


class OrderLog(BaseCreated):
    class STATUS(models.TextChoices):
        SUCCESS = "success", "Success"
        NOTICE = "notice", "Notice"
        WARN = "warn", "Warn"
        FAILED = "failed", "Failed"

    order = models.ForeignKey("Order", models.CASCADE, related_name="logs")
    status = models.CharField(max_length=16, choices=STATUS.choices)
    title = models.CharField(max_length=256)
    data = models.JSONField(default=dict)

    def __str__(self) -> str:
        return f"ID={self.pk}"

    class Meta:
        app_label = "order"
        ordering = ["-created"]
