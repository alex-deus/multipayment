from datetime import datetime

from django_dynamic_fixture import G

from django.db.models import QuerySet
from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import ServicePayoutSerializer
from apps.common.models import METHOD, Service
from apps.merchant.models import Merchant, MerchantProvider
from apps.provider.models import ProviderCurrency, ProviderPayoutField, ProviderPayoutInputSchema, ProviderService
from project.middlewares import SignatureMiddleware


class ServicePayoutListTest(BaseApiTest):
    url_named = "api_v1:merchant:service-payout-list"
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

        service: Service = G(Service, method=METHOD.BANK_QR, is_active=True)
        provider_service: ProviderService = G(ProviderService, service=service)
        G(ProviderPayoutField, provider_service=provider_service)
        G(ProviderPayoutInputSchema)
        schema: ProviderPayoutInputSchema = G(ProviderPayoutInputSchema, provider_service=provider_service)
        G(ProviderCurrency, provider=provider_service.provider)

        G(MerchantProvider, merchant=self.merchant, provider=provider_service.provider)

        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 200)

        queryset: QuerySet[ProviderService] = ProviderService.objects.filter(pk=provider_service.pk)
        self.assertListInResponse(ServicePayoutSerializer, queryset, response)
