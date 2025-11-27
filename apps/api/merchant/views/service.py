import logging

from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics
from rest_framework.response import Response

from django.db.models import QuerySet

from apps.api.docs.schema import CREATED_PARAMS, MERCHANT_PARAMS
from apps.common import models
from apps.provider.models import ProviderOrderField, ProviderService

from .. import serializers

__all__ = ["ServiceOrderListView", "ServicePayoutListView"]


logger = logging.getLogger("django.request")


class ServiceOrderListView(generics.ListAPIView):
    serializer_class = serializers.ServiceOrderSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["method"]

    def get_queryset(self) -> QuerySet[models.Service]:
        services_id: QuerySet[int] = (
            ProviderOrderField.objects.filter(provider_service__service__is_active=True)
            .values_list("provider_service__service_id", flat=True)
            .distinct()
        )
        queryset: QuerySet[models.Service] = (
            models.Service.objects.filter(is_active=True, id__in=services_id)
            .select_related("image")
            .select_related("processing")
        )

        return queryset

    @swagger_auto_schema(
        tags=["service"],
        operation_description="Список сервисов для создания заявок",
        responses={200: serializers.ServiceOrderSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class ServicePayoutListView(generics.ListAPIView):
    serializer_class = serializers.ServicePayoutSerializer
    filter_backends = [DjangoFilterBackend]

    def get_queryset(self) -> QuerySet[ProviderService]:
        ids: QuerySet[int] = self.request.merchant.providers.values_list("provider_id", flat=True)
        queryset: QuerySet[ProviderService] = ProviderService.objects.filter(provider_id__in=ids)

        return queryset

    @swagger_auto_schema(
        tags=["service"],
        operation_description="Список сервисов для выплат",
        responses={200: serializers.ServicePayoutSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)
