from uuid import uuid4

import requests_mock
from django_dynamic_fixture import G
from mock import MagicMock, patch
from parameterized import parameterized

from django.urls import reverse

from apps.api.base_test import BaseApiTest
from apps.merchant.models import Merchant
from apps.order.models import Order


@patch("apps.api.callback.views.OrderCallbackNetex24lView.check_signature")
class CallbackNetex24Test(BaseApiTest):
    url: str
    headers = {"Authorization": "ECDSA 123"}
    post_data = {
        "EntityType": "Invoice",
        "Id": "1111",
        "ExternalId": str(uuid4()),
        "Status": "Paid",
        "Amount": 11.00,
        "PaidAmount": 11.00,
        "UsdtPrice": 65.12,
    }

    merchant: Merchant

    def setUp(self) -> None:
        super(CallbackNetex24Test, self).setUp()

        self.url = reverse("api_v1:callback:netex24-order")

    def test_success(self, m: MagicMock) -> None:
        instance: Order = G(
            Order,
            id=self.post_data["ExternalId"],
            status=Order.STATUS.NEED_PAY,
            amount=int(self.post_data["Amount"]),
            provider_external_id=self.post_data["Id"],
            callback_url="https://example.com/callback",
        )

        with requests_mock.Mocker() as m_requests:
            m_requests.post(instance.callback_url, status_code=200, text="OK")

            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                response = self.client.post(self.url, data=self.post_data, headers=self.headers)
                self.assertResponseStatus(response, 200)

        instance.refresh_from_db()
        self.assertEqual(instance.status, Order.STATUS.PAYED)

        self.assertEqual(m.call_count, 1)
        self.assertEqual(instance.pk, m.call_args[0][0].pk)

        self.assertEqual(len(callbacks), 1)

    @parameterized.expand([-1, +1])
    def test_recalculate(self, m: MagicMock, diff: int) -> None:
        instance: Order = G(
            Order,
            id=self.post_data["ExternalId"],
            status=Order.STATUS.NEED_PAY,
            amount=int(self.post_data["Amount"]) + diff,
            provider_external_id=self.post_data["Id"],
        )

        response = self.client.post(self.url, data=self.post_data, headers=self.headers)
        self.assertResponseStatus(response, 200)

        instance.refresh_from_db()
        self.assertEqual(instance.status, Order.STATUS.RECALCULATED)

        self.assertEqual(m.call_count, 1)
        self.assertEqual(instance.pk, m.call_args[0][0].pk)

    def test_unknown_external_id(self, m: MagicMock) -> None:
        response = self.client.post(self.url, data=self.post_data, headers=self.headers)
        self.assertResponseStatus(response, 404)

        self.assertEqual(m.call_count, 0)
