from jsoneditor.forms import JSONEditor

from django.contrib import admin
from django.db.models import JSONField
from django.utils.safestring import mark_safe

from . import models

__all__ = ["JSONFieldAdminMixin", "ReadOnlyMixin"]


@admin.register(models.Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name", "slug"]


@admin.register(models.Processing)
class ProcessingAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name", "slug"]


@admin.register(models.ServiceImage)
class ServiceImageAdmin(admin.ModelAdmin):
    list_display = ["name", "get_image_preview"]
    search_fields = ["name"]

    @mark_safe
    def get_image_preview(self, obj: models.ServiceImage) -> str:
        return f"<img src='{obj.image.url}' width='100' height='100' />"

    get_image_preview.short_description = "Preview"


@admin.register(models.Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["id", "method", "processing", "get_image_preview"]
    list_filter = ["processing", "method"]
    search_fields = ["method__name", "processing__name"]
    radio_fields = {"processing": admin.HORIZONTAL, "method": admin.HORIZONTAL, "image": admin.HORIZONTAL}

    @mark_safe
    def get_image_preview(self, obj: models.Service) -> str:
        return f"<img src='{obj.image.image.url}' width='100' height='100' />"

    get_image_preview.short_description = "Preview"


class JSONFieldAdminMixin:
    formfield_overrides = {
        JSONField: {
            "widget": JSONEditor(
                attrs={"style": "min-height: 350px;"}, init_options={"mode": "code", "modes": ["code", "tree"]}
            )
        },
    }


class ReadOnlyMixin:
    def has_add_permission(self, *args, **kwargs) -> bool:
        return False

    def has_delete_permission(self, *args, **kwargs) -> bool:
        return False
