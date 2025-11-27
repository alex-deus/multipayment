from datetime import datetime

from django_dynamic_fixture import G

from django.db.models import QuerySet
from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import ServiceOrderSerializer
from apps.common.models import METHOD, Processing, Service
from apps.merchant.models import Merchant
from apps.order.models import Direction
from apps.provider.models import ProviderOrderField
from project.middlewares import SignatureMiddleware


class ServiceOrderListTest(BaseApiTest):
    url_named = "api_v1:merchant:service-order-list"
    url: str
    headers: dict
    created = datetime.utcnow().isoformat()

    def setUp(self) -> None:
        super().setUp()

        self.merchant: Merchant = G(Merchant)

        self.url = reverse(self.url_named)

        signature = SignatureMiddleware._make_signature(self.merchant.secret, {"created": self.created})
        self.headers = {"Merchant": self.merchant.uuid, "Signature": signature}

    def test_success(self) -> None:
        G(Service, method=METHOD.BANK, is_active=False)
        service: Service = G(Service, method=METHOD.BANK, is_active=False)
        G(ProviderOrderField, provider_service__service=service)
        G(Direction, service=service)
        processing: Processing = G(Processing)
        service: Service = G(Service, method=METHOD.BANK_QR, is_active=True, processing=processing)
        G(ProviderOrderField, provider_service__service=service)
        G(Direction, service=service)

        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 200)

        queryset: QuerySet[Service] = Service.objects.filter(pk=service.pk)
        self.assertListInResponse(ServiceOrderSerializer, queryset, response)
