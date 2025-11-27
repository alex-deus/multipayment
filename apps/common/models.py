from django.db import models

__all__ = [
    "METHOD",
    "BaseIsActive",
    "BaseCreated",
    "BaseUpdated",
    "BaseCreatedUpdated",
    "Currency",
    "Processing",
    "ServiceImage",
    "Service",
]


class METHOD(models.TextChoices):
    SBP = "sbp", "СБП"
    P2P = "p2p", "p2p"
    QR = "qr", "QR"
    BANK = "bank", "Банк"
    BANK_QR = "bank_qr", "Банк QR"


class BaseIsActive(models.Model):
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True


class BaseCreated(models.Model):
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class BaseUpdated(models.Model):
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseCreatedUpdated(BaseCreated, BaseUpdated):
    class Meta:
        abstract = True


class Currency(models.Model):
    name = models.CharField(max_length=32, unique=True)
    slug = models.SlugField(max_length=32, unique=True)

    def __str__(self) -> str:
        return self.name.upper()

    class Meta:
        app_label = "common"
        verbose_name = "валюту"
        verbose_name_plural = "Валюты"


class Processing(models.Model):
    name = models.CharField(max_length=32, unique=True)
    slug = models.SlugField(max_length=32, unique=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        app_label = "common"
        verbose_name = "процессинг"
        verbose_name_plural = "Процессинги"


class ServiceImage(models.Model):
    name = models.CharField(max_length=32, unique=True)
    image = models.ImageField(unique="services_images")

    def __str__(self) -> str:
        return self.name

    class Meta:
        app_label = "common"
        verbose_name = "картинка"
        verbose_name_plural = "Картинки сервисов"


class Service(BaseIsActive):
    method = models.CharField(max_length=8, choices=METHOD.choices, verbose_name="Метод")
    processing = models.ForeignKey("Processing", models.CASCADE, blank=True, null=True)
    image = models.ForeignKey("ServiceImage", models.CASCADE, verbose_name="Иконка")

    def __str__(self) -> str:
        return f"{self.get_method_display()} {self.processing or ''}"

    class Meta:
        app_label = "common"
        unique_together = ["processing", "method"]
        verbose_name = "сервис"
        verbose_name_plural = "Сервисы"
