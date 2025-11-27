from nested_inline.admin import NestedModelAdmin, NestedStackedInline

from django.contrib import admin

from apps.common.admin import JSONFieldAdminMixin

from . import models


@admin.register(models.Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]


class ProviderOrderFieldInlineAdmin(NestedStackedInline):
    model = models.ProviderOrderField
    extra = 0
    max_num = 1
    fk_name = "provider_service"


class ProviderBalanceFieldInlineAdmin(NestedStackedInline):
    model = models.ProviderBalanceField
    extra = 0
    max_num = 1
    fk_name = "provider_service"


class ProviderPayoutFieldInlineAdmin(NestedStackedInline):
    model = models.ProviderPayoutField
    extra = 0
    max_num = 1
    fk_name = "provider_service"


class PayoutInputSchemaInlineAdmin(JSONFieldAdminMixin, NestedStackedInline):
    model = models.ProviderPayoutInputSchema
    extra = 0
    max_num = 1
    fk_name = "provider_service"


class ProviderServiceInlineAdmin(JSONFieldAdminMixin, NestedStackedInline):
    inlines = [
        ProviderOrderFieldInlineAdmin,
        ProviderBalanceFieldInlineAdmin,
        ProviderPayoutFieldInlineAdmin,
        PayoutInputSchemaInlineAdmin,
    ]
    model = models.ProviderService
    fk_name = "provider"
    extra = 0


class ProviderCurrencyInlineAdmin(NestedStackedInline):
    model = models.ProviderCurrency
    extra = 0
    fk_name = "provider"
    fieldsets = (("Service", {"fields": (("currency", "field"),)}),)


@admin.register(models.Provider)
class ProviderAdmin(NestedModelAdmin):
    inlines = [ProviderServiceInlineAdmin, ProviderCurrencyInlineAdmin]
    list_display = ["name", "project", "package", "is_active"]
    search_fields = ["name", "project", "package__name"]
    list_filter = ["is_active", "package"]
    radio_fields = {"package": admin.HORIZONTAL}
    list_editable = ["is_active"]


@admin.register(models.PayoutInputSchema)
class PayoutInputSchemaAdmin(JSONFieldAdminMixin, admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]
