from typing import Optional

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response

from django.db import transaction
from django.db.models import QuerySet

from apps.api.docs.schema import CREATED_PARAMS, MERCHANT_PARAMS, SIGNATURE_PARAMS
from apps.common.utils import get_object_or_none
from apps.payout import tasks
from apps.payout.models import Payout

from .. import serializers

__all__ = ["PayoutCreateListView", "PayoutRetrieveView"]


class PayoutCreateListView(generics.ListCreateAPIView):
    serializer_class = serializers.PayoutCreateListRetrieveSerializer

    def get_queryset(self) -> QuerySet[Payout]:
        return Payout.objects.filter(merchant=self.request.merchant)

    @swagger_auto_schema(
        tags=["payout"],
        operation_description="Создание выплаты",
        request_body=serializers.PayoutCreateListRetrieveSerializer,
        responses={200: serializers.PayoutCreateListRetrieveSerializer()},
        manual_parameters=MERCHANT_PARAMS + SIGNATURE_PARAMS,
    )
    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # TODO: to use transactions
        merchant_external_id: Optional[str] = request.data.get("merchant_external_id")
        instance: Payout | None = get_object_or_none(
            Payout, merchant=self.request.merchant, merchant_external_id=merchant_external_id
        )
        if instance:
            status_code = status.HTTP_200_OK
        else:
            status_code = status.HTTP_201_CREATED
            instance: Payout = self.perform_create(serializer)

        serializer = serializers.PayoutCreateListRetrieveSerializer(instance=instance)
        headers = self.get_success_headers(serializer.data)

        return Response(serializer.data, status=status_code, headers=headers)

    def perform_create(self, serializer: serializers.PayoutCreateListRetrieveSerializer) -> Payout:
        instance: Payout = serializer.save(merchant=self.request.merchant)

        linked_task = tasks.send_payout_callback.s(instance.pk)
        transaction.on_commit(lambda: tasks.make_withdrawal.apply_async(args=[instance.pk], link=linked_task))

        return instance

    @swagger_auto_schema(
        tags=["payout"],
        operation_description="Список выплат",
        responses={200: serializers.PayoutCreateListRetrieveSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class PayoutRetrieveView(generics.RetrieveAPIView):
    serializer_class = serializers.PayoutCreateListRetrieveSerializer

    def get_queryset(self) -> QuerySet[Payout]:
        return Payout.objects.filter(merchant=self.request.merchant)

    @swagger_auto_schema(
        tags=["payout"],
        operation_description="Данные выплаты",
        responses={200: serializers.PayoutCreateListRetrieveSerializer()},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def retrieve(self, request: Request, *args, **kwargs) -> Response:
        return super().retrieve(request, *args, **kwargs)
