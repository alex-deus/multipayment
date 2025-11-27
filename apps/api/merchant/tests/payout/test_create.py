import requests_mock
from django_dynamic_fixture import G

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.common.models import Currency
from apps.merchant.models import Merchant, MerchantProvider
from apps.payout.models import Payout
from apps.provider.models import (
    Package,
    PayoutInputSchema,
    Provider,
    ProviderCurrency,
    ProviderPayoutInputSchema,
    ProviderService,
)
from project.middlewares import SignatureMiddleware


class PayoutCreateTest(BaseApiTest):
    url: str
    url_named: str = "api_v1:merchant:payout-create-list"

    post_data = {
        "amount": 10033.0,
        "currency": None,
        "data": {
            "card": 1234123412341234,
            "phone": 79998887766,
            "name": "Ivan Ivanov",
        },
        "merchant_external_id": "123",
        "project": None,
        "service": None,
        "callback_url": "https://example.com/callback",
    }

    payout_schema = {
        "type": "object",
        "properties": {
            "card": {"type": "number"},
            "phone": {"type": "number"},
            "name": {"type": "string"},
        },
    }

    currency: Currency
    merchant: Merchant
    package: Package
    provider: Provider
    merchant_provider: MerchantProvider
    payout_input_schema: PayoutInputSchema
    provider_service: ProviderService

    def setUp(self) -> None:
        super(PayoutCreateTest, self).setUp()

        self.currency: Currency = G(Currency)
        self.merchant: Merchant = G(Merchant)
        self.package: Package = G(Package, name="test")
        self.provider: Provider = G(Provider, package=self.package)
        G(ProviderCurrency, provider=self.provider, currency=self.currency)
        self.merchant_provider: MerchantProvider = G(MerchantProvider, merchant=self.merchant, provider=self.provider)
        self.payout_input_schema: PayoutInputSchema = G(PayoutInputSchema, schema=self.payout_schema)
        self.provider_service: ProviderService = G(ProviderService, provider=self.provider)
        self.provider_payout_input_schema = G(
            ProviderPayoutInputSchema, provider_service=self.provider_service, schema=self.payout_input_schema
        )

        self.url = reverse(self.url_named)
        self.post_data.update(
            {
                "project": self.provider.project,
                "currency": self.currency.slug,
                "service": self.provider_service.service.pk,
            }
        )

    def test_succeed(self) -> None:
        headers = {
            "Merchant": self.merchant.uuid,
            "Signature": SignatureMiddleware._make_signature(self.merchant.secret, self.post_data),
        }

        with requests_mock.Mocker() as m:
            m.post(self.post_data["callback_url"], status_code=200, text="OK")

            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                response = self.client.post(self.url, data=self.post_data, headers=headers)
                self.assertResponseStatus(response, 201)

        instance: Payout = Payout.objects.first()
        self.assertEquals(instance.merchant, self.merchant)
        self.assertEquals(instance.project, self.provider)
        # self.assertEquals(instance.status, Payout.STATUS.NEED_PAY)
        self.assertEquals(instance.merchant_external_id, self.post_data["merchant_external_id"])
        self.assertEquals(instance.service.pk, self.post_data["service"])
        self.assertEquals(instance.currency.slug, self.post_data["currency"])
        self.assertEquals(instance.amount, self.post_data["amount"])
        self.assertDictEqual(instance.data, self.post_data["data"])

        self.assertEqual(len(callbacks), 1)
