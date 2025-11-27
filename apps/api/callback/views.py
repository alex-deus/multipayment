import json
import logging
import traceback
from decimal import Decimal
from typing import Optional

from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from django.core.handlers.wsgi import WSGIRequest
from django.db import transaction

from apps.merchant.models import MerchantProvider
from apps.order.models import Order, OrderLog
from apps.order.tasks import send_order_callback
from apps.payout.models import Payout, PayoutLog
from apps.payout.tasks import send_payout_callback
from apps.provider.tasks import check_callback_signature

from . import serializers
from .parsers import Netex24Parser

__all__ = ["OrderCallbackNetex24lView", "PayoutCallbackNetex24lView", "TestCallbackOutView", "TestCallbackMerchantView"]

logger = logging.getLogger("django.request")


class CheckSignatureMixin:
    @staticmethod
    def check_signature(instance: Order | Payout, request: WSGIRequest) -> None:
        params = {"provider": instance.direction.provider, "merchant": instance.merchant}
        merchant_provider: MerchantProvider = MerchantProvider.objects.get(**params)

        args = [merchant_provider.pk, request.headers.get("Authorization").split(" ")[1], request.body]
        result = check_callback_signature.apply_async(args=args)
        result.wait(interval=0.5)

        if not result.result:
            raise ValidationError("Signature is not valid")


class OrderCallbackNetex24lView(CheckSignatureMixin, APIView):
    parser_classes = [Netex24Parser]

    @swagger_auto_schema(auto_schema=None)
    def post(self, request: WSGIRequest, format=None):
        data = json.loads(request.body.decode())
        serializer = serializers.OrderCallbackNetex24Serializer(data=data)
        serializer.is_valid(raise_exception=True)

        instance: Optional[Order] = get_object_or_404(
            Order, id=serializer.data["ExternalId"], provider_external_id=serializer.data["Id"]
        )

        try:
            self.check_signature(instance, request)

        except ValidationError as e:
            OrderLog.objects.create(
                order=instance,
                status=OrderLog.STATUS.FAILED,
                title="Callback: подпись не совпала",
                data=serializer.data,
            )

            return Response({})

        except Exception as e:
            OrderLog.objects.create(
                order=instance,
                status=OrderLog.STATUS.FAILED,
                title="Callback: ошибка при проверке подписи",
                data={"data": serializer.data, "trace": traceback.format_exc()},
            )

            raise e

        if instance.status == Order.STATUS.NEED_PAY:
            if serializer.data["Status"] == serializers.OrderCallbackNetex24Serializer.STATUS.PAID.value:
                if instance.amount == Decimal(serializer.data["PaidAmount"]):
                    instance.status = Order.STATUS.PAYED

                    log_status = OrderLog.STATUS.SUCCESS
                    log_title = f"оплачен"
                else:
                    instance.recalculated_amount = serializer.data["PaidAmount"]
                    instance.status = Order.STATUS.RECALCULATED

                    log_status = OrderLog.STATUS.WARN
                    log_title = f"сумма не совпала"

                instance.save()

                transaction.on_commit(lambda: send_order_callback.apply_async(args=[None, instance.pk]))
            else:
                log_status = OrderLog.STATUS.WARN
                log_title = f"др. статус: '{serializer.data['Status']}'"
        else:
            log_status = OrderLog.STATUS.WARN
            log_title = "ордер уже оплачен"

        OrderLog.objects.create(order=instance, status=log_status, title=f"Callback: {log_title}", data=serializer.data)

        return Response({})


class PayoutCallbackNetex24lView(CheckSignatureMixin, APIView):
    parser_classes = [Netex24Parser]

    @swagger_auto_schema(auto_schema=None)
    def post(self, request: WSGIRequest, format=None):
        data = json.loads(request.body.decode())
        serializer = serializers.PayoutCallbackNetex24Serializer(data=data)
        serializer.is_valid(raise_exception=True)

        instance: Optional[Payout] = get_object_or_404(Payout, id=serializer.data["ExternalId"])

        try:
            self.check_signature(instance, request)

        except ValidationError as e:
            instance.status = Payout.STATUS.FAILED
            instance.save()

            PayoutLog.objects.create(
                order=instance,
                status=PayoutLog.STATUS.FAILED,
                title="Callback: подпись не совпала",
                data=serializer.data,
            )

            return Response({})

        except Exception as e:
            instance.status = Payout.STATUS.FAILED
            instance.save()

            PayoutLog.objects.create(
                order=instance,
                status=PayoutLog.STATUS.FAILED,
                title="Callback: ошибка при проверке подписи",
                data={"data": serializer.data, "trace": traceback.format_exc()},
            )

            raise e

        if instance.status == Payout.STATUS.NEED_PAY:
            if serializer.data["Status"] == serializers.PayoutCallbackNetex24Serializer.STATUS.SENT.value:
                instance.status = Payout.STATUS.SUCCESS
                instance.save()

                transaction.on_commit(lambda: send_payout_callback.apply_async(args=[None, instance.pk]))

                log_title = "подтвержден"
                log_status = PayoutLog.STATUS.SUCCESS
            else:
                log_title = f"непонятный статус: '{serializer.data['Status']}'"
                log_status = PayoutLog.STATUS.FAILED
        else:
            log_title = f"уже оплачено"
            log_status = PayoutLog.STATUS.FAILED

        PayoutLog.objects.create(payout=instance, title=f"Callback: {log_title}", status=log_status)

        return Response({}, status=status.HTTP_200_OK)


class TestCallbackOutView(APIView):
    @swagger_auto_schema(auto_schema=None)
    def post(self, request, *args, **kwargs) -> Response:
        return Response({})


class TestCallbackMerchantView(APIView):
    @swagger_auto_schema(auto_schema=None)
    def post(self, request, *args, **kwargs) -> Response:
        return Response({})
