from datetime import datetime

from django_dynamic_fixture import G

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.api.merchant.serializers import PayoutCreateListRetrieveSerializer
from apps.payout.models import Payout
from project.middlewares import SignatureMiddleware


class PayoutRetrieveTest(BaseApiTest):
    url_named: str = "api_v1:merchant:payout-retrieve"
    created = datetime.utcnow().isoformat()

    def test_succeed(self) -> None:
        instance: Payout = G(Payout)

        url = reverse(self.url_named, args=[instance.pk])
        signature = SignatureMiddleware._make_signature(instance.merchant.secret, {"created": self.created})
        headers = {"Merchant": instance.merchant.uuid, "Signature": signature}
        response = self.client.get(url, {"created": self.created}, headers=headers)

        self.assertResponseStatus(response, 200)

        self.assertRetrieveInResponse(PayoutCreateListRetrieveSerializer, instance, response)
