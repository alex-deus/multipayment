from django.db import models

from apps.common.models import BaseIsActive

__all__ = [
    "Package",
    "Provider",
    "ProviderCurrency",
    "ProviderService",
    "ProviderOrderField",
    "ProviderBalanceField",
    "ProviderPayoutField",
    "PayoutInputSchema",
    "ProviderPayoutInputSchema",
]


class Package(models.Model):
    name = models.CharField(max_length=128, unique=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        app_label = "provider"
        verbose_name = "класс"
        verbose_name_plural = "Классы"


class Provider(BaseIsActive):
    name = models.CharField(max_length=128, unique=True, verbose_name="Имя", help_text="Внутренее имя")
    project = models.SlugField(max_length=32, unique=True, verbose_name="Имя проекта для мерчанта")
    package = models.ForeignKey("Package", models.CASCADE, verbose_name="Python класс")

    def __str__(self) -> str:
        return self.name

    class Meta:
        app_label = "provider"
        verbose_name = "провайдера"
        verbose_name_plural = "Провайдеры"

    @property
    def klass(self):
        return __import__(f"apps.provider.providers.{self.package.name}", fromlist=["Provider"]).Provider()


class ProviderCurrency(models.Model):
    provider = models.ForeignKey("Provider", models.CASCADE, related_name="provider_currencies")
    currency = models.ForeignKey("common.Currency", models.CASCADE)
    field = models.CharField(max_length=32)

    def __str__(self) -> str:
        return f"{self.provider} {self.currency}"

    class Meta:
        app_label = "provider"
        unique_together = ["provider", "currency"]
        verbose_name = "валюту"
        verbose_name_plural = "Валюты провайдера"


class ProviderService(models.Model):
    provider = models.ForeignKey("Provider", models.CASCADE)
    service = models.ForeignKey("common.Service", models.CASCADE)

    def __str__(self) -> str:
        return f"{self.provider.name} {self.service}"

    class Meta:
        app_label = "provider"
        unique_together = ["service", "provider"]


class ProviderOrderField(models.Model):
    provider_service = models.OneToOneField("ProviderService", models.CASCADE, related_name="order_field")
    field = models.CharField(max_length=128)

    def __str__(self) -> str:
        return self.field

    class Meta:
        app_label = "provider"
        unique_together = ["provider_service", "field"]
        verbose_name = "Поле для order"
        verbose_name_plural = "Поле для order"


class ProviderBalanceField(models.Model):
    provider_service = models.OneToOneField("ProviderService", models.CASCADE, related_name="balance_field")
    field = models.CharField(max_length=128)

    def __str__(self) -> str:
        return self.field

    class Meta:
        app_label = "provider"
        unique_together = ["provider_service", "field"]
        verbose_name = "Поле для баланса"
        verbose_name_plural = "Поле для баланса"


class ProviderPayoutField(models.Model):
    provider_service = models.OneToOneField("ProviderService", models.CASCADE, related_name="payout_field")
    field = models.CharField(max_length=128)

    def __str__(self) -> str:
        return self.field

    class Meta:
        app_label = "provider"
        unique_together = ["provider_service", "field"]
        verbose_name = "Поле для выплаты"
        verbose_name_plural = "Поле для выплаты"


class PayoutInputSchema(models.Model):
    name = models.CharField(max_length=32, unique=True)
    schema = models.JSONField(default=dict, blank=True, null=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        app_label = "provider"
        verbose_name = "JSON схема для выплаты"
        verbose_name_plural = "JSON схема для выплаты"


class ProviderPayoutInputSchema(models.Model):
    provider_service = models.OneToOneField("ProviderService", models.CASCADE, related_name="payout_schema")
    schema = models.ForeignKey("PayoutInputSchema", models.CASCADE)

    def __str__(self) -> str:
        return str(self.provider_service)

    class Meta:
        app_label = "provider"
        unique_together = ["provider_service", "schema"]
        verbose_name = "JSON схема для выплаты"
        verbose_name_plural = "JSON схема для выплаты"
