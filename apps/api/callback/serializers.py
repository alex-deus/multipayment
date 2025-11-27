from enum import Enum

from rest_framework import serializers

__all__ = ["OrderCallbackNetex24Serializer", "PayoutCallbackNetex24Serializer"]


class OrderCallbackNetex24Serializer(serializers.Serializer):
    class STATUS(Enum):
        PAID = "Paid"

    Id = serializers.IntegerField(min_value=1, required=True)
    ExternalId = serializers.CharField(required=True)
    Status = serializers.ChoiceField(choices=[s.value for s in STATUS], required=True)
    PaidAmount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=1, required=True)


class PayoutCallbackNetex24Serializer(serializers.Serializer):
    class STATUS(Enum):
        PAID = "Paid"
        SENT = "Sent"

    Amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    Id = serializers.IntegerField(min_value=1, required=True)
    ExternalId = serializers.CharField(required=True)
    Status = serializers.ChoiceField(choices=[s.value for s in STATUS], required=True)
