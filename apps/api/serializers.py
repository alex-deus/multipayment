from rest_framework import serializers

from apps.common.models import METHOD, Currency, Processing, Service, ServiceImage
from apps.common.utils import get_object_or_none
from apps.provider.models import Provider

__all__ = [
    "ProjectField",
    "CurrencyField",
    "MethodField",
    "ServiceImageField",
    #
    "ProcessingSerializer",
    "ServiceSerializer",
    "CurrencySerializer",
]


class ProjectField(serializers.Field):
    def to_representation(self, instance: Provider) -> str:
        return instance.project

    def to_internal_value(self, project: str) -> Provider:
        instance: Provider | None = get_object_or_none(Provider, project=project)
        if instance:
            return instance
        else:
            raise serializers.ValidationError("Unknown project name")


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ["slug", "name"]


class CurrencyField(serializers.Field):
    def to_representation(self, instance: Currency) -> dict | None:
        if not instance:
            return

        serializer = CurrencySerializer(instance=instance)

        return serializer.data

    def to_internal_value(self, slug: str | None) -> Currency | None:
        if not slug:
            return

        instance: Currency | None = get_object_or_none(Currency, slug=slug)
        if instance:
            return instance
        else:
            raise serializers.ValidationError("Unknown slug")


class MethodField(serializers.Field):
    def to_representation(self, slug: str) -> str:
        return slug

    def to_representation(self, method: str) -> dict:
        name = {c[0]: c[1] for c in METHOD.choices}.get(method)

        return {"slug": method, "name": name}


class ServiceImageField(serializers.Field):
    def to_representation(self, instance: ServiceImage) -> str | None:
        if instance.image:
            return instance.image.url


class ProcessingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Processing
        fields = ["slug", "name"]


class ServiceSerializer(serializers.ModelSerializer):
    method = MethodField()
    processing = ProcessingSerializer(required=False)
    image = ServiceImageField()

    class Meta:
        model = Service
        fields = ["id", "method", "processing", "image"]
