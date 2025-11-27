from uuid import uuid4

import requests_mock
from django_dynamic_fixture import G

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import OrderCreateListRetrieveSerializer
from apps.common.models import Currency, Service
from apps.merchant.models import Merchant, MerchantProvider
from apps.order.models import Direction, Order
from apps.provider.models import Package, Provider, ProviderService
from apps.provider.providers.test import Provider as ProviderTestClass
from project.middlewares import SignatureMiddleware


class OrderCreateTest(BaseApiTest):
    url: str
    headers = {}
    post_data = {
        "amount": 211.0,
        "callback_url": "https://merchant.com/callback",
        "currency": None,
        "merchant_external_id": str(uuid4()),
        "redirect_url_success": "https://merchant.com/success",
        "redirect_url_failed": "https://merchant.com/failed",
        "service": None,
    }

    currency: Currency
    merchant: Merchant
    package: Package
    provider: Provider
    service: Service
    merchant_provider: MerchantProvider

    def setUp(self) -> None:
        super(OrderCreateTest, self).setUp()

        self.currency: Currency = G(Currency)
        self.merchant: Merchant = G(Merchant)
        self.provider: Provider = G(Provider, package__name="test", name="test")
        self.service: Service = G(Service, is_active=True)
        self.merchant_provider: MerchantProvider = G(MerchantProvider, merchant=self.merchant, provider=self.provider)
        self.provider_service: ProviderService = G(ProviderService, provider=self.provider, service=self.service)

        self.url = reverse("api_v1:merchant:order-create")
        self.headers = {"merchant": self.merchant.uuid}
        self.post_data.update({"currency": self.currency.slug})

    def test_succeed(self) -> None:
        direction: Direction = G(
            Direction,
            is_active=True,
            provider=self.provider,
            service=self.service,
            currency=self.currency,
            min_amount=self.post_data["amount"] - 1,
            max_amount=self.post_data["amount"] + 1,
        )

        post_data = self.post_data.copy()
        post_data["service"] = self.service.pk

        headers = self.headers.copy()
        headers["Signature"] = SignatureMiddleware._make_signature(self.merchant.secret, post_data)

        with requests_mock.Mocker() as m_request:
            m_request.post(self.post_data["callback_url"], status_code=200, text="OK")

            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                response = self.client.post(self.url, data=post_data, headers=headers)
                self.assertResponseStatus(response, 201)

        self.assertOrdersCount(1)

        instance: Order = Order.objects.first()
        self.assertIsNotNone(instance)
        self.assertEquals(instance.status, Order.STATUS.NEED_PAY)
        self.assertEquals(instance.merchant, self.merchant)
        self.assertEquals(instance.service_id, post_data["service"])
        self.assertEquals(instance.amount, post_data["amount"])
        self.assertEquals(instance.currency.slug, post_data["currency"])
        self.assertEquals(instance.direction, direction)
        self.assertDictEqual(instance.requisites, ProviderTestClass.REQUISITES)
        self.assertIsNotNone(instance.sent)
        self.assertIsNone(instance.failed)
        self.assertIsNotNone(instance.expired)

        self.assertEqual(len(callbacks), 1)

    def test_unknown_merchant(self) -> None:
        headers = {
            "merchant": "unknown",
            "Signature": SignatureMiddleware._make_signature(self.merchant.secret, self.post_data),
        }

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=self.post_data, headers=headers)

        self.assertResponseStatus(response, 400)

        self.assertOrdersCount(0)

        self.assertEqual(len(callbacks), 0)

    def test_deactivated_merchant(self) -> None:
        self.merchant.is_active = False
        self.merchant.save()

        headers = self.headers.copy()
        headers["Signature"] = SignatureMiddleware._make_signature(self.merchant.secret, self.post_data)

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=self.post_data, headers=headers)
        self.assertResponseStatus(response, 403)

        self.assertOrdersCount(0)

        self.assertEqual(len(callbacks), 0)

    def test_wrong_signature(self) -> None:
        headers = self.headers.copy()
        headers["Signature"] = "123"

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=self.post_data, headers=headers)
        self.assertResponseStatus(response, 400)

        self.assertOrdersCount(0)

        self.assertEqual(len(callbacks), 0)

    def test_no_signature(self) -> None:
        headers = self.headers.copy()

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=self.post_data, headers=headers)
        self.assertResponseStatus(response, 400)

        self.assertOrdersCount(0)

        self.assertEqual(len(callbacks), 0)

    def test_repeat_merchant_id(self) -> None:
        order: Order = G(Order, merchant=self.merchant, merchant_external_id=self.post_data["merchant_external_id"])

        post_data = self.post_data.copy()
        post_data["service"] = order.service.pk

        headers = self.headers.copy()
        headers["Signature"] = SignatureMiddleware._make_signature(self.merchant.secret, post_data)

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=post_data, headers=headers)

        self.assertResponseStatus(response, 200)

        self.assertOrdersCount(1)

        instance: Order = Order.objects.first()
        self.assertRetrieveInResponse(OrderCreateListRetrieveSerializer, instance, response)

        self.assertEqual(len(callbacks), 0)

    def test_not_activated_service(self) -> None:
        direction: Direction = G(
            Direction,
            currency=self.post_data["currency"],
            min_amount=self.post_data["amount"] - 1,
            max_amount=self.post_data["amount"] + 1,
            service__is_active=False,
        )

        post_data = self.post_data.copy()
        post_data["service"] = direction.service.pk

        headers = self.headers.copy()
        headers["Signature"] = SignatureMiddleware._make_signature(self.merchant.secret, post_data)

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.url, data=post_data, headers=headers)
        self.assertResponseStatus(response, 201)

        instance: Order = Order.objects.first()

        self.assertRetrieveInResponse(OrderCreateListRetrieveSerializer, instance, response)

        self.assertEquals(instance.status, Order.STATUS.NO_DIRECTIONS)
        self.assertEquals(instance.merchant, self.merchant)
        self.assertEquals(instance.amount, self.post_data["amount"])
        self.assertEquals(instance.currency.slug, self.post_data["currency"])
        self.assertIsNone(instance.direction)
        self.assertDictEqual(instance.requisites, {})
        self.assertIsNone(instance.sent)
        self.assertIsNone(instance.failed)
        self.assertIsNone(instance.expired)

        self.assertEqual(len(callbacks), 1)
