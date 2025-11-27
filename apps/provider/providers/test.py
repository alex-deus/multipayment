from datetime import timedelta

from django.utils import timezone

from apps.merchant.models import MerchantProvider
from apps.order.models import Order, OrderLog
from apps.payout.models import Payout

from .base import BaseProvider


class Provider(BaseProvider):
    REQUISITES = {"card": "4444 5555 6666 7777"}

    @classmethod
    def _create_order(cls, order: Order) -> None:
        digits = str(int(order.amount))
        if digits.endswith("11"):
            order.sent = timezone.now()
            order.expired = timezone.now() + timedelta(minutes=10)
            order.requisites = cls.REQUISITES
            order.status = Order.STATUS.NEED_PAY

            OrderLog.objects.create(order=order, status=OrderLog.STATUS.FAILED, title="Успешно отправлен", data={})

        elif digits.endswith("22"):
            order.sent = timezone.now()
            order.expired = timezone.now() + timedelta(minutes=2)
            order.status = Order.STATUS.RECALCULATED
            order.requisites = cls.REQUISITES
            order.recalculated_amount = order.amount + 1

            OrderLog.objects.create(order=order, status=OrderLog.STATUS.FAILED, title="Успешно отправлен", data={})

        elif digits.endswith("33"):
            order.status = Order.STATUS.FAILED
            order.failed = timezone.now()

            OrderLog.objects.create(order=order, status=OrderLog.STATUS.FAILED, title="Ошибка", data={})

        elif digits.endswith("44"):
            order.requisites = cls.REQUISITES
            order.status = Order.STATUS.EXPIRED
            order.sent = timezone.now()
            order.expired = timezone.now() + timedelta(seconds=1)

            OrderLog.objects.create(order=order, status=OrderLog.STATUS.FAILED, title="Успешно отправлен", data={})

        else:
            order.requisites = cls.REQUISITES
            order.status = Order.STATUS.PAYED
            order.sent = timezone.now()
            order.expired = timezone.now() + timedelta(minutes=10)

            OrderLog.objects.create(order=order, status=OrderLog.STATUS.FAILED, title="Успешно отправлен", data={})

        order.save()

    @classmethod
    def get_balance(cls, merchant_provider: MerchantProvider) -> list[dict]:
        balances = []
        for currency in merchant_provider.provider.provider_currencies.all():
            balances.append(
                {"currency": {"slug": currency.currency.slug, "name": currency.currency.name}, "amount": 1.0}
            )

        return balances

    @classmethod
    def make_withdrawal(cls, payout: Payout) -> None:
        digits = str(int(payout.amount))
        if digits.endswith("11"):
            payout.status = Payout.STATUS.NOT_ENOUGH_BALANCE
        elif digits.endswith("22"):
            payout.status = Payout.STATUS.FAILED
        elif digits.endswith("33"):
            payout.status = Payout.STATUS.NEED_PAY
        else:
            payout.status = Payout.STATUS.SUCCESS
        payout.save()
