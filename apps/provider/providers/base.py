import abc

from apps.merchant.models import MerchantProvider
from apps.order.models import Order
from apps.payout.models import Payout

__all__ = ["BaseCallbackSignature", "BaseProvider"]


class BaseProvider(abc.ABC):
    @classmethod
    def create_order(cls, order: Order) -> None:
        cls._create_order(order)

    @classmethod
    @abc.abstractmethod
    def _create_order(cls, order: Order) -> None:
        ...

    @classmethod
    @abc.abstractmethod
    def get_balance(cls, merchant_provider: MerchantProvider) -> list[dict]:
        ...

    @classmethod
    @abc.abstractmethod
    def make_withdrawal(cls, payout: Payout) -> None:
        ...


class BaseCallbackSignature(abc.ABC):
    @classmethod
    @abc.abstractmethod
    def check_callback_signature(cls, config: dict, signature_hex: str, body: bytes) -> bool:
        ...
