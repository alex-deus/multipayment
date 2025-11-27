from django.contrib import admin

from apps.common.admin import JSONFieldAdminMixin

from . import models


class ProviderInlineAdmin(JSONFieldAdminMixin, admin.StackedInline):
    extra = 0
    model = models.MerchantProvider
    radio_fields = {"provider": admin.HORIZONTAL}


@admin.register(models.Merchant)
class MerchantAdmin(admin.ModelAdmin):
    inlines = [ProviderInlineAdmin]
    list_display = ["name", "uuid", "secret", "is_active", "can_use_project", "created", "updated"]
    list_editable = ["is_active", "can_use_project"]
    list_filter = ["is_active", "can_use_project", "created", "updated"]
    search_fields = ["name", "uuid", "secret"]
