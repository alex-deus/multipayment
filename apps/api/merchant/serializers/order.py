from rest_framework import serializers

from apps.api.serializers import CurrencyField, ProjectField, ServiceSerializer
from apps.common.models import Service
from apps.common.utils import get_object_or_none
from apps.order.models import Order

__all__ = ["OrderCreateListRetrieveSerializer"]


class ServiceOrderField(serializers.Field):
    def to_representation(self, instance: Service) -> Service:
        serializer = ServiceSerializer(instance=instance)

        return serializer.data

    def to_internal_value(self, service_id: int | None) -> Service | None:
        if not service_id:
            return

        instance: Service | None = get_object_or_none(Service, pk=service_id)
        if instance:
            return instance
        else:
            raise serializers.ValidationError(f"Unknown Service ID={service_id}")


class StatusField(serializers.Field):
    def to_representation(self, status: str) -> str:
        return status

    def to_representation(self, status: str) -> dict:
        name = {c[0]: c[1] for c in Order.STATUS.choices}.get(status)

        return {"slug": status, "name": name}


class OrderCreateListRetrieveSerializer(serializers.ModelSerializer):
    currency = CurrencyField()
    project = ProjectField(required=False)
    service = ServiceOrderField()
    status = StatusField(required=False)

    class Meta:
        model = Order
        fields = [
            "id",
            "merchant_external_id",
            "status",
            "project",
            #
            "service",
            "currency",
            "amount",
            "recalculated_amount",
            "requisites",
            #
            "created",
            "updated",
            "failed",
            "expired",
            #
            "callback_url",
            "redirect_url_success",
            "redirect_url_failed",
        ]
        read_only_fields = [
            "id",
            "status",
            "requisites",
            "recalculated_amount",
            "created",
            "updated",
            "failed",
            "expired",
        ]
