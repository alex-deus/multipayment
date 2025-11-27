import logging

from django.contrib.auth.models import AbstractUser

__all__ = ["User"]

logger = logging.getLogger("django.request")


class User(AbstractUser):
    def __str__(self) -> str:
        return self.email

    class Meta:
        app_label = "users"
        verbose_name = "пользователь"
        verbose_name_plural = "Пользователи"
