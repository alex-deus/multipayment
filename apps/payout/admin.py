from django.contrib import admin

from apps.common.admin import JSONFieldAdminMixin, ReadOnlyMixin

from . import models


class PayoutLogInlineAdmin(JSONFieldAdminMixin, ReadOnlyMixin, admin.StackedInline):
    model = models.PayoutLog
    extra = 0
    fieldsets = [
        ("Main", {"fields": ["status", "title"]}),
        ("Request", {"classes": ["collapse", "open"], "fields": ["data"]}),
    ]


@admin.register(models.Payout)
class PayoutAdmin(JSONFieldAdminMixin, admin.ModelAdmin):
    inlines = [PayoutLogInlineAdmin]
    list_display = ["id", "status", "merchant", "project", "service", "currency", "amount", "created", "updated"]
    list_filter = ["status", "project", "service", "currency", "merchant", "created", "updated"]
    search_fields = ["id", "provider_external_id"]
