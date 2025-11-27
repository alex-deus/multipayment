import base64
from hashlib import sha512

import requests_mock
from django_dynamic_fixture import G
from ecdsa import SigningKey, VerifyingKey
from parameterized import parameterized

from apps.common.base_test import BaseTest
from apps.common.utils import make_signature
from apps.order.models import Config, Order, OrderLog
from apps.order.tasks import send_order_callback


class TestSendOrderCallback(BaseTest):
    order: Order
    config: Config

    CALLBACK_URL = "https://example.com/callback"

    def setUp(self) -> None:
        super().setUp()

        private_key = SigningKey.generate(hashfunc=sha512)
        private = private_key.to_pem()
        public = private_key.verifying_key.to_pem()
        self.config: Config = G(
            Config,
            callback_public_key_base64=base64.b64encode(public).decode(),
            callback_private_key_base64=base64.b64encode(private).decode(),
        )

        self.order: Order = G(Order, callback_url=self.CALLBACK_URL)

    def test_success(self) -> None:
        with requests_mock.Mocker() as m:
            m.post(self.CALLBACK_URL, status_code=200)

            send_order_callback(None, self.order.pk)

        count: int = OrderLog.objects.count()
        self.assertEqual(count, 2)

        order_log: OrderLog = OrderLog.objects.all()[0]
        self.assertEqual(order_log.order, self.order)
        self.assertEqual(order_log.status, OrderLog.STATUS.SUCCESS)

        order_log: OrderLog = OrderLog.objects.all()[1]
        self.assertEqual(order_log.order, self.order)
        self.assertEqual(order_log.status, OrderLog.STATUS.NOTICE)

    @parameterized.expand([400, 401, 403, 404, 500, 501, 502, 503])
    def test_wrong_response(self, status_code: int) -> None:
        with requests_mock.Mocker() as m:
            m.post(self.CALLBACK_URL, status_code=status_code)

            send_order_callback(None, self.order.pk)

        count: int = OrderLog.objects.count()
        self.assertEqual(count, 2)

        order_log: OrderLog = OrderLog.objects.all()[0]
        self.assertEqual(order_log.order, self.order)
        self.assertEqual(order_log.status, OrderLog.STATUS.FAILED)

        order_log: OrderLog = OrderLog.objects.all()[1]
        self.assertEqual(order_log.order, self.order)
        self.assertEqual(order_log.status, OrderLog.STATUS.NOTICE)

    def test_sign_callback_request(self) -> None:
        data = {"k1": "v", "e": None, "i": {"k2": "v"}}
        signature_hex = make_signature(data)

        message = 'i={"k2": "v"}|k1=v'
        verifying_key = VerifyingKey.from_pem(base64.b64decode(self.config.callback_public_key_base64).decode(), sha512)
        is_verified = verifying_key.verify(bytes.fromhex(signature_hex), message.encode())

        self.assertTrue(is_verified)
