import logging

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics
from rest_framework.response import Response

from apps.common.models import Currency

from .. import serializers

__all__ = ["CurrencyListView"]

logger = logging.getLogger("django.request")


class CurrencyListView(generics.ListAPIView):
    queryset = Currency.objects.all()
    serializer_class = serializers.CurrencySerializer

    @swagger_auto_schema(
        tags=["currency"],
        operation_description="Список валют",
        responses={200: serializers.CurrencySerializer(many=True)},
    )
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)
