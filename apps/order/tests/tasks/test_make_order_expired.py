from datetime import timedelta

from django_dynamic_fixture import G
from parameterized import parameterized

from django.utils import timezone

from apps.common.base_test import BaseTest
from apps.order.models import Order
from apps.order.tasks import make_order_expired


class MakeOrderExpiredTest(BaseTest):
    @parameterized.expand(Order.STATUSES_NOT_TERMINATED)
    def test_success(self, status: Order.STATUS) -> None:
        instance: Order = G(Order, status=status, expired=timezone.now() - timedelta(minutes=1))

        make_order_expired()

        instance.refresh_from_db()
        self.assertEqual(instance.status, Order.STATUS.EXPIRED)

    @parameterized.expand(Order.STATUSES_TERMINATED)
    def test_terminated_statuses(self, status: Order.STATUS) -> None:
        instance: Order = G(Order, status=status, expired=timezone.now() - timedelta(minutes=1))

        make_order_expired()

        instance.refresh_from_db()
        self.assertEqual(instance.status, status)
