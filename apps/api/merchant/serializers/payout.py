import logging

from jsonschema.exceptions import ValidationError
from jsonschema.validators import validate
from rest_framework import serializers

from apps.api.serializers import CurrencyField, ProjectField
from apps.payout.models import Payout
from apps.provider.models import Provider, ProviderService

__all__ = ["PayoutCreateListRetrieveSerializer"]

logger = logging.getLogger("django.request")


class PayoutCreateListRetrieveSerializer(serializers.ModelSerializer):
    custom_error_messages = {
        "not_available_project": "Project is not available",
    }

    project = ProjectField()
    currency = CurrencyField()

    class Meta:
        model = Payout
        exclude = ["merchant", "provider_external_id"]
        read_only_fields = ["id", "status", "created", "updated"]

    def validate_project(self, data: Provider) -> Provider:
        is_exists: bool = self.context["request"].merchant.providers.filter(provider=data).exists()
        if not is_exists:
            raise serializers.ValidationError(self.custom_error_messages["not_available_project"])

        return data

    def validate(self, data: dict) -> dict:
        try:
            provider_service = ProviderService.objects.get(provider=data["project"], service=data["service"])
            validate(data["data"], provider_service.payout_schema.schema.schema)
        except ProviderService.DoesNotExist as e:
            logger.warning(f"ProviderService for {data['project']=} {data['method']=} does not exists")
            raise e
        except ValidationError:
            raise serializers.ValidationError(self.custom_error_messages["not_available_project"], "data")

        return data
