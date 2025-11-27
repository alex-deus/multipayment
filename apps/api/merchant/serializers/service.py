from rest_framework import serializers

from django.db.models import QuerySet

from apps.api.serializers import CurrencySerializer, ServiceSerializer
from apps.common.models import Currency, Service
from apps.order.models import Direction
from apps.provider.models import ProviderService

__all__ = ["ServiceOrderSerializer", "ServicePayoutSerializer"]


class ServiceOrderSerializer(ServiceSerializer):
    currencies = serializers.SerializerMethodField()

    @staticmethod
    def get_currencies(obj: Service) -> list[dict]:
        ids = Direction.objects.filter(service=obj).values_list("currency_id", flat=True)
        queryset: QuerySet[Currency] = Currency.objects.filter(id__in=ids)

        serializer = CurrencySerializer(instance=queryset, many=True)

        return serializer.data

    class Meta:
        model = Service
        fields = ["id", "method", "processing", "image", "currencies"]


class ServicePayoutSerializer(serializers.ModelSerializer):
    service = ServiceSerializer()
    project = serializers.SerializerMethodField()
    schema = serializers.SerializerMethodField()
    currencies = serializers.SerializerMethodField()

    @staticmethod
    def get_project(obj: ProviderService) -> str:
        return obj.provider.project

    @staticmethod
    def get_schema(obj: ProviderService) -> dict:
        return obj.payout_schema.schema.schema

    @staticmethod
    def get_currencies(obj: ProviderService) -> list[dict]:
        ids: QuerySet[int] = obj.provider.provider_currencies.values_list("currency_id", flat=True)
        queryset: QuerySet[Currency] = Currency.objects.filter(id__in=ids)

        serializer = CurrencySerializer(instance=queryset, many=True)

        return serializer.data

    class Meta:
        model = ProviderService
        fields = ["service", "project", "schema", "currencies"]
