import base64
import json
from hashlib import sha512

import requests
from dateutil.parser import parse
from ecdsa import SigningKey, VerifyingKey

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from apps.merchant.models import MerchantProvider
from apps.order.models import Order, OrderLog
from apps.payout.models import Payout, PayoutLog
from apps.provider.models import ProviderCurrency, ProviderService

from .base import BaseCallbackSignature, BaseProvider


class Provider(BaseProvider, BaseCallbackSignature):
    BASE_URL = "https://rt-demo.netex24.net/api"

    @classmethod
    def _create_order(cls, order: Order) -> None:
        merchant_provider: MerchantProvider = order.merchant.providers.get(provider=order.direction.provider)
        config: dict = merchant_provider.config
        currency: ProviderCurrency = merchant_provider.provider.provider_currencies.get(currency=order.currency)

        params = {
            "provider": merchant_provider.provider,
            "service__method": order.direction.service.method,
            "service__processing": order.direction.service.processing,
        }
        provider_service: ProviderService = ProviderService.objects.get(**params)

        url = f"{cls.BASE_URL}/merchant/Invoice/Create"
        request_data = {
            "projectId": config["project_id"],
            "paymentMethod": provider_service.order_field.field,
            "clientId": str(order.merchant.uuid),
            "externalId": str(order.id),
            "currency": currency.field,
            "amount": int(order.amount),
            "callbackUri": f"{settings.BASE_URL}{reverse('api_v1:callback:netex24-order')}",
        }

        signature = cls._make_signature(config, json.dumps(request_data))
        headers = {"ECDSA": signature, "Content-Type": "application/json"}

        response = requests.post(url, data=json.dumps(request_data), headers=headers)  # nosec: B113

        log_data = {
            "request": {
                "url": url,
                "headers": request_data,
                "data": request_data,
            },
            "response": {
                "status": response.status_code,
                "elapsed": response.elapsed.microseconds,
            },
        }
        try:
            log_data["response"]["data"] = response.json()
        except Exception as e:
            log_data["response"]["text"] = response.text

        if not response.ok:
            OrderLog.objects.create(
                order=order, status=OrderLog.STATUS.FAILED, title="Неверный статус HTTP запроса", data=log_data
            )

            raise Exception()

        response_data: dict = response.json()
        has_error = response_data.get("errorCode")
        if has_error:
            order.status = Order.STATUS.FAILED
            order.save()

            OrderLog.objects.create(
                order=order, status=OrderLog.STATUS.FAILED, title="Код ошибки в теле ответа", data=log_data
            )
        else:
            order.provider_external_id = response_data.get("id")
            # TODO: сделать мапинг
            order.requisites = {
                "card_number": response_data.get("cardNumber"),
                "card_holder": response_data.get("cardHolder"),
                "phone_number": response_data.get("phoneNumber"),
                "bank": response_data.get("bank"),  # TODO: to use choice
            }
            order.sent = timezone.now()
            order.expired = parse(response_data.get("expiryDate"))
            order.status = Order.STATUS.NEED_PAY
            order.save()

            OrderLog.objects.create(
                order=order, status=OrderLog.STATUS.SUCCESS, title="Ордер успешно создан", data=log_data
            )

    @classmethod
    def get_balance(cls, merchant_provider: MerchantProvider) -> list[dict]:
        signature: str = cls._make_signature(merchant_provider.config, "")

        url = f"{cls.BASE_URL}/merchant/Balance/GetBalance"
        headers = {"accept": "application/json", "ECDSA": signature}
        response: requests.Response = requests.get(url, headers=headers)  # nosec: B113

        data: dict = response.json()
        merchant_provider.provider.provider_currencies.all()
        balance = float(data.get("availableBalance"))

        return [{"amount": balance, "currency": {"slug": "rub", "name": "Российский рубль"}}]

    @classmethod
    def make_withdrawal(cls, payout: Payout) -> None:
        config: dict = payout.merchant.providers.get(provider=payout.project).config
        currency: ProviderCurrency = payout.project.provider_currencies.get(currency=payout.currency)

        params = {
            "provider": payout.project,
            "service__method": payout.service.method,
            "service__processing": payout.service.processing,
        }
        provider_service: ProviderService = ProviderService.objects.get(**params)

        callback_uri = f"{settings.BASE_URL}{reverse('api_v1:callback:netex24-payout')}"
        request_data = {
            "projectId": config["project_id"],
            "clientId": str(payout.merchant.uuid),
            "externalId": str(payout.pk),
            "paymentMethod": provider_service.payout_field.field,
            "currency": currency.field,
            "amount": int(payout.amount),
            "callbackUri": callback_uri,
        }
        request_data.update(payout.data)

        signature = cls._make_signature(config, json.dumps(request_data))
        headers = {"ECDSA": signature, "Content-Type": "application/json"}

        url = f"{cls.BASE_URL}/merchant/Withdrawal/Create"
        response = requests.post(url, data=json.dumps(request_data), headers=headers)  # nosec: B113

        log_data = {
            "request": {
                "url": url,
                "headers": request_data,
                "data": request_data,
            },
            "response": {
                "status": response.status_code,
                "elapsed": response.elapsed.microseconds,
            },
        }
        try:
            log_data["response"]["data"] = response.json()
        except Exception as e:
            log_data["response"]["text"] = response.text

        if response.ok:
            response_data: dict = response.json()

            has_error = response_data.get("errorCode")
            if has_error:
                payout.status = Order.STATUS.FAILED
                PayoutLog.objects.create(
                    payout=payout, status=OrderLog.STATUS.FAILED, title="Код ошибки в теле ответа", data=log_data
                )
            else:
                payout.external_id = response_data["id"]
                payout.status = Payout.STATUS.NEED_PAY

                PayoutLog.objects.create(
                    payout=payout, status=PayoutLog.STATUS.SUCCESS, title="Ордер успешно создан", data=log_data
                )
        else:
            PayoutLog.objects.create(
                payout=payout, status=PayoutLog.STATUS.FAILED, title="Неверный статус HTTP запроса", data=log_data
            )
            payout.status = Payout.STATUS.FAILED

        payout.save()

    @classmethod
    def check_callback_signature(cls, config: dict, signature_hex: str, body: bytes) -> bool:
        key = VerifyingKey.from_der(base64.b64decode(config["public_key_base64"]))
        if_verify = key.verify(bytes.fromhex(signature_hex), body.decode().lower().encode(), sha512)

        return if_verify

    @staticmethod
    def _make_signature(config: dict, request_data: str) -> str:
        api_id: str = config["api_id"]
        private_key_base64: str = config["private_key_base64"]

        private_key = SigningKey.from_der(base64.b64decode(private_key_base64))
        signing_data = (request_data + api_id).lower().encode()
        signature = private_key.sign(signing_data, hashfunc=sha512)
        signature_hex = signature.hex()

        auth_header_value = signature_hex + ":" + api_id

        return auth_header_value
