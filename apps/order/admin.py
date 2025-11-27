from solo.admin import SingletonModelAdmin

from django.contrib import admin

from apps.common.admin import JSONFieldAdminMixin, ReadOnlyMixin

from . import models

admin.site.register(models.Config, SingletonModelAdmin)


@admin.register(models.Direction)
class DirectionAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "is_active",
        "provider",
        "service",
        "currency",
        "min_amount",
        "max_amount",
        "created",
        "updated",
    ]
    radio_fields = {"provider": admin.HORIZONTAL, "currency": admin.HORIZONTAL}
    list_editable = ["is_active", "min_amount", "max_amount"]
    list_filter = ["is_active", "provider", "currency", "service", "created", "updated"]
    fieldsets = (("Main", {"fields": ("is_active", "provider", "service", "currency", ("min_amount", "max_amount"))}),)


class CallbackInlineAdmin(JSONFieldAdminMixin, admin.StackedInline):
    model = models.Callback
    extra = 0
    radio_fields = {"request_method": admin.HORIZONTAL}
    readonly_fields = ["created"]
    fieldsets = (
        ("Main", {"fields": ("order", "created")}),
        (
            "Request",
            {
                "classes": ("collapse", "open"),
                "fields": ("request_method", "request_url", "request_data", "request_headers"),
            },
        ),
        ("Response", {"classes": ("collapse", "open"), "fields": ("response_status_code", "response_data", "error")}),
    )


class LogOrderInlineAdmin(JSONFieldAdminMixin, admin.StackedInline):
    model = models.OrderLog
    extra = 0
    fieldsets = [
        ("Main", {"fields": ["status", "title"]}),
        ("Request", {"classes": ["collapse", "open"], "fields": ["data"]}),
    ]


class OrderDirectionInlineAdmin(ReadOnlyMixin, admin.StackedInline):
    model = models.OrderDirection
    extra = 0
    fields = ["direction", "created"]
    readonly_fields = ["created"]


@admin.register(models.Order)
class OrderAdmin(JSONFieldAdminMixin, admin.ModelAdmin):
    inlines = [CallbackInlineAdmin, LogOrderInlineAdmin, OrderDirectionInlineAdmin]
    fieldsets = (
        ("Service", {"fields": ("status", "merchant", "direction")}),
        (
            "Merchant request",
            {
                "fields": (
                    "merchant_external_id",
                    "project",
                    "currency",
                    "service",
                    "amount",
                    "callback_url",
                    "redirect_url_success",
                    "redirect_url_failed",
                )
            },
        ),
        ("Provider response", {"fields": ("provider_external_id", "recalculated_amount", "requisites")}),
        ("Dates", {"fields": ("sent", "expired", "failed", ("created", "updated"))}),
        ("Callback", {"fields": ("callback_is_sent", "callback_count", "callback_next_sending")}),
    )
    readonly_fields = ["created", "updated", "sent", "failed", "expired"]
    list_display = [
        "id",
        "status",
        "merchant_external_id",
        "merchant",
        "project",
        "service",
        "amount",
        "currency",
        "direction",
        "created",
        "updated",
        "sent",
        "failed",
        "expired",
    ]
    list_filter = ["status", "merchant", "service", "currency", "created", "updated", "sent", "failed", "expired"]
    search_fields = ["id", "merchant_external_id", "project_id"]
    radio_fields = {"status": admin.HORIZONTAL, "merchant": admin.HORIZONTAL, "project": admin.HORIZONTAL}


@admin.register(models.Callback)
class CallbackAdmin(ReadOnlyMixin, JSONFieldAdminMixin, admin.ModelAdmin):
    raw_id_fields = ["order"]
    radio_fields = {"request_method": admin.HORIZONTAL}
    list_display = ["id", "order", "response_status_code", "response_elapsed", "created"]
    list_filter = ["created"]
    search_fields = ["order__uuid", "order__merchant_external_id", "order__merchant__id"]
    readonly_fields = ["created"]
    fieldsets = (
        ("Main", {"fields": ("order", "created", "response_elapsed")}),
        (
            "Request",
            {
                "classes": ("collapse", "open"),
                "fields": ("request_timeout", "request_method", "request_url", "request_data", "request_headers"),
            },
        ),
        ("Response", {"classes": ("collapse", "open"), "fields": ("response_status_code", "response_data", "error")}),
    )
