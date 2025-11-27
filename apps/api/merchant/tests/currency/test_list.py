from django_dynamic_fixture import G

from django.db.models import QuerySet
from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import CurrencySerializer
from apps.common.models import Currency, Service


class CurrencyListTest(BaseApiTest):
    url_named = "api_v1:merchant:currency-list"
    url: str

    def setUp(self) -> None:
        super().setUp()

        self.url = reverse(self.url_named)

    def test_success(self) -> None:
        G(Currency)
        G(Currency)

        response = self.client.get(self.url)
        self.assertResponseStatus(response, 200)

        queryset: QuerySet[Service] = Currency.objects.all()
        self.assertListInResponse(CurrencySerializer, queryset, response)
