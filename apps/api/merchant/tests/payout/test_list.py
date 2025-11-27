from datetime import datetime

from django_dynamic_fixture import G

from django.db.models import QuerySet
from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import PayoutCreateListRetrieveSerializer
from apps.payout.models import Payout
from project.middlewares import SignatureMiddleware


class PayoutListTest(BaseApiTest):
    url: str
    url_named: str = "api_v1:merchant:payout-create-list"

    headers = {}
    created = datetime.utcnow().isoformat()

    payout: Payout

    def setUp(self) -> None:
        super(PayoutListTest, self).setUp()

        self.payout: Payout = G(Payout)

        self.url = reverse(self.url_named)
        signature = SignatureMiddleware._make_signature(self.payout.merchant.secret, {"created": self.created})
        self.headers = {"Merchant": self.payout.merchant.uuid, "Signature": signature}

    def test_succeed(self) -> None:
        G(Payout)

        response = self.client.get(self.url, {"created": self.created}, headers=self.headers)

        self.assertResponseStatus(response, 200)

        queryset: QuerySet[Payout] = Payout.objects.filter(merchant=self.payout.merchant)
        self.assertListInResponse(PayoutCreateListRetrieveSerializer, queryset, response)
