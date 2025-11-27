from datetime import datetime

from django_dynamic_fixture import G

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.common.models import Currency
from apps.merchant.models import Merchant, MerchantProvider
from apps.provider.models import Package, Provider, ProviderCurrency
from project.middlewares import SignatureMiddleware


class BalanceListTest(BaseApiTest):
    currency: Currency
    merchant: Merchant
    package: Package
    provider: Provider
    merchant_provider: MerchantProvider

    url_named = "api_v1:merchant:balance-project-list"
    url: str
    headers: dict
    created = datetime.utcnow().isoformat()

    def setUp(self) -> None:
        super(BalanceListTest, self).setUp()

        self.currency: Currency = G(Currency)
        self.merchant: Merchant = G(Merchant)
        self.package: Package = G(Package, name="test")
        self.provider: Provider = G(Provider, package=self.package)
        G(ProviderCurrency, provider=self.provider, currency=self.currency)
        self.merchant_provider: MerchantProvider = G(MerchantProvider, merchant=self.merchant, provider=self.provider)

        self.url = reverse(self.url_named)
        signature = SignatureMiddleware._make_signature(self.merchant.secret, {"created": self.created})
        self.headers = {"Merchant": self.merchant.uuid, "Signature": signature}

    def test_success(self) -> None:
        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)
        self.assertResponseStatus(response, 200)
