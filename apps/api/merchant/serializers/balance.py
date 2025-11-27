from rest_framework import serializers

from apps.provider.models import Provider

__all__ = ["BalanceProjectListSerializer", "BalanceSerializer"]


class BalanceProjectListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = ["project"]


class BalanceSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    currency = serializers.JSONField()
