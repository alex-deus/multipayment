import logging
from typing import Optional

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response

from django.db import transaction
from django.db.models import QuerySet

from apps.api.docs.schema import CREATED_PARAMS, MERCHANT_PARAMS, SIGNATURE_PARAMS
from apps.common.utils import get_object_or_none
from apps.order import tasks
from apps.order.models import Direction, Order

from .. import serializers

__all__ = ["OrderCreateView", "OrderRetrieveInternalView", "OrderRetrieveExternalView"]

logger = logging.getLogger("django.request")


class OrderCreateView(generics.ListCreateAPIView):
    serializer_class = serializers.OrderCreateListRetrieveSerializer

    def get_queryset(self) -> QuerySet[Order]:
        return Order.objects.filter(merchant=self.request.merchant)

    @swagger_auto_schema(
        tags=["order"],
        operation_description="Создание заявки",
        request_body=serializers.OrderCreateListRetrieveSerializer,
        responses={201: serializers.OrderCreateListRetrieveSerializer()},
        manual_parameters=MERCHANT_PARAMS + SIGNATURE_PARAMS,
    )
    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # TODO: to use transactions
        merchant_external_id: Optional[str] = request.data.get("merchant_external_id")
        instance: Order = get_object_or_none(
            Order, merchant=self.request.merchant, merchant_external_id=merchant_external_id
        )
        if instance:
            status_code = status.HTTP_200_OK
        else:
            status_code = status.HTTP_201_CREATED
            instance: Order = self.perform_create(serializer)

        serializer = serializers.OrderCreateListRetrieveSerializer(instance=instance)
        headers = self.get_success_headers(serializer.data)

        return Response(serializer.data, status=status_code, headers=headers)

    def perform_create(self, serializer: serializers.OrderCreateListRetrieveSerializer) -> Order:
        instance: Order = serializer.save(merchant=self.request.merchant)

        direction: Optional[Direction] = instance.select_direction()
        if direction:
            instance.direction = direction
            instance.save(update_fields=["direction"])

            linked_task = tasks.send_order_callback.s(instance.pk)
            transaction.on_commit(lambda: tasks.create_order.apply_async(args=[instance.pk], link=linked_task))
        else:
            instance.status = Order.STATUS.NO_DIRECTIONS
            instance.save()

            transaction.on_commit(lambda: tasks.send_order_callback.apply_async(args=[None, instance.pk]))

        return instance

    @swagger_auto_schema(
        tags=["order"],
        operation_description="Список заявок",
        responses={200: serializers.OrderCreateListRetrieveSerializer(many=True)},
        manual_parameters=MERCHANT_PARAMS + SIGNATURE_PARAMS + CREATED_PARAMS,
    )
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class OrderRetrieveInternalView(generics.RetrieveAPIView):
    serializer_class = serializers.OrderCreateListRetrieveSerializer

    @swagger_auto_schema(
        tags=["order"],
        operation_description="Данные заявки по ID",
        responses={200: serializers.OrderCreateListRetrieveSerializer()},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    def get_queryset(self) -> QuerySet[Order]:
        return Order.objects.filter(merchant=self.request.merchant)


class OrderRetrieveExternalView(generics.RetrieveAPIView):
    serializer_class = serializers.OrderCreateListRetrieveSerializer
    lookup_field = "merchant_external_id"

    @swagger_auto_schema(
        tags=["order"],
        operation_description="Данные заявки по ID мерчанта",
        responses={200: serializers.OrderCreateListRetrieveSerializer()},
        manual_parameters=MERCHANT_PARAMS + CREATED_PARAMS,
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    def get_queryset(self) -> QuerySet[Order]:
        return Order.objects.filter(merchant=self.request.merchant)
