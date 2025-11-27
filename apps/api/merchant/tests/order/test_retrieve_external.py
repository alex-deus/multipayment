from datetime import datetime
from uuid import uuid4

from django_dynamic_fixture import G

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import OrderCreateListRetrieveSerializer
from apps.common.models import Processing, Service
from apps.order.models import Order
from project.middlewares import SignatureMiddleware


class OrderRetrieveExternalTest(BaseApiTest):
    instance: Order

    url_named = "api_v1:merchant:order-detail-external"
    url: str
    headers: dict
    created = datetime.utcnow().isoformat()

    def setUp(self) -> None:
        super(OrderRetrieveExternalTest, self).setUp()

        processing: Processing = G(Processing)
        service: Service = G(Service, processing=processing)
        self.instance: Order = G(Order, service=service)

        self.url = reverse(self.url_named, args=[self.instance.merchant_external_id])
        signature = SignatureMiddleware._make_signature(self.instance.merchant.secret, {"created": self.created})
        self.headers = {"Merchant": self.instance.merchant.uuid, "Signature": signature}

    def test_success(self) -> None:
        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 200)

        self.assertRetrieveInResponse(OrderCreateListRetrieveSerializer, self.instance, response)

    def test_deactivated_merchant(self) -> None:
        self.instance.merchant.is_active = False
        self.instance.merchant.save()

        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 403)

    def test_unknown_merchant(self) -> None:
        response = self.client.get(self.url, {"created": self.created}, headers={"merchant": "unknown"})
        self.assertResponseStatus(response, 400)

    def test_alien(self) -> None:
        instance: Order = G(Order)

        url = reverse(self.url_named, args=[instance.merchant_external_id])
        response = self.client.get(url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 404)

    def test_not_found(self) -> None:
        url = reverse(self.url_named, args=[str(uuid4())])
        response = self.client.get(url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 404)
