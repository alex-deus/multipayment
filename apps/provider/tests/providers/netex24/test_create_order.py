from datetime import datetime

import requests_mock
from django_dynamic_fixture import G

from apps.common.base_test import BaseTest
from apps.merchant.models import Merchant, MerchantProvider
from apps.order.models import Order
from apps.provider.models import Provider, ProviderCurrency, ProviderOrderField, ProviderService
from apps.provider.providers.netex24 import Provider as ProviderClass


class Netex24CreateOrderTest(BaseTest):
    provider: Provider
    provider_currency: ProviderCurrency
    provider_service: ProviderService

    ORDER_FIELD = "CardToCardTinkoff"

    RESPONSE_DATA = {
        "id": "1",
        "cardNumber": "123",
        "cardHolder": "ivan",
        "phoneNumber": "79998887744",
        "bank": "b",
        "expiryDate": datetime.now().isoformat(),
    }

    def setUp(self) -> None:
        super().setUp()

        self.provider: Provider = G(Provider)
        self.merchant: Merchant = G(Merchant)
        self.provider_service: ProviderService = G(ProviderService, provider=self.provider)
        self.provider_order_field: ProviderOrderField = G(
            ProviderOrderField, provider_service=self.provider_service, field=self.ORDER_FIELD
        )
        self.merchant_provider = G(
            MerchantProvider,
            merchant=self.merchant,
            provider=self.provider,
            config={
                "project_id": "1",
                "api_id": "2",
                "private_key_base64": "MIHcAgEBBEIAHrJyCAPO6Toxo65Z3gCUz6eiu8OJ4u2TIilE2Vs2QA77/Xg6hAne0yvYfSBfyB0cSpxGzYCxO3868Ld6tfIHzlWgBwYFK4EEACOhgYkDgYYABAEOLL7mronaRzQrarhPw4cDKAzd05fFI1bKFY75ZlOM0yKokg9mt0lpxkptsW0PbmGEnaIduz2CEFd9LC4eNXAB7AC3n1nBhtu4dc64b0LhE7Wbs6lN8Hi9ChNDwcVBQQ4gjf1JMp2LVwT/wvGprZfwo0n2Wddgr/zHg1Fd5ZzLOSkPTA==",  # noqa
            },
        )
        self.provider_currency: ProviderCurrency = G(ProviderCurrency, provider=self.provider)

    def test_success(self) -> None:
        order: Order = G(
            Order,
            merchant=self.merchant,
            project=self.provider,
            currency=self.provider_currency.currency,
            amount=111.22,
            direction__provider=self.provider,
        )

        with requests_mock.Mocker() as m:
            m.post(f"{ProviderClass.BASE_URL}/merchant/Invoice/Create", json=self.RESPONSE_DATA, status_code=200)

            ProviderClass().create_order(order)

        order.refresh_from_db()

        self.assertEqual(order.provider_external_id, self.RESPONSE_DATA["id"])
        self.assertEqual(order.requisites["card_number"], self.RESPONSE_DATA["cardNumber"])
        self.assertEqual(order.requisites["card_holder"], self.RESPONSE_DATA["cardHolder"])
        self.assertEqual(order.requisites["phone_number"], self.RESPONSE_DATA["phoneNumber"])
        self.assertEqual(order.requisites["bank"], self.RESPONSE_DATA["bank"])
        self.assertIsNotNone(order.expired)
        self.assertIsNotNone(order.sent)
        self.assertEqual(order.status, Order.STATUS.NEED_PAY)
