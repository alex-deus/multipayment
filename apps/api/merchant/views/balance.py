from drf_yasg.utils import swagger_auto_schema
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from django.db.models import QuerySet

from apps.api.docs.schema import CREATED_PARAMS, MERCHANT_PARAMS
from apps.merchant import tasks
from apps.merchant.models import MerchantProvider
from apps.provider.models import Provider

from .. import serializers

__all__ = ["BalanceProjectListView", "BalanceRetrieveView"]


class BalanceProjectListView(APIView):
    @swagger_auto_schema(
        tags=["balance"],
        operation_description="Список доступных проектов для получения баланса",
        responses={200: serializers.BalanceProjectListSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def get(self, request, format=None) -> Response:
        queryset: QuerySet[int] = MerchantProvider.objects.filter(merchant=request.merchant).values_list(
            "provider_id", flat=True
        )
        queryset: QuerySet[Provider] = Provider.objects.filter(id__in=queryset)

        serializer = serializers.BalanceProjectListSerializer(instance=queryset, many=True)

        return Response({"results": serializer.data})


class BalanceRetrieveView(APIView):
    @swagger_auto_schema(
        tags=["balance"],
        operation_description="Получение баланса для указанного проекта",
        responses={200: serializers.BalanceSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def get(self, request, project: str, format=None) -> Response:
        params = {"merchant": self.request.merchant, "provider__project": project}
        instance: MerchantProvider = get_object_or_404(MerchantProvider, **params)

        task = tasks.get_balance.apply_async(args=[instance.pk])
        result: list[dict] = task.wait(interval=0.5)

        serializer = serializers.BalanceSerializer(many=True, data=result)
        serializer.is_valid(raise_exception=True)

        return Response({"results": serializer.data})
