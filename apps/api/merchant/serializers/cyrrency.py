from rest_framework import serializers

from apps.common.models import Currency

__all__ = ["CurrencySerializer"]


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ["name", "slug"]
