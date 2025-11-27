import hmac
import json
import logging
import re
from datetime import datetime, timedelta
from hashlib import sha512
from uuid import UUID

from dateutil.parser import parse
from ipware import get_client_ip
from pytz import utc

from django.core.handlers.wsgi import WSGIRequest
from django.http import HttpResponseNotAllowed, JsonResponse

from apps.common.utils import get_object_or_none
from apps.merchant.models import Merchant

logger_auth = logging.getLogger("auth")
logger_request = logging.getLogger("django.request")


class DjangoLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: WSGIRequest):
        response = self.get_response(request)

        message = f"[{response.status_code}] {request.method} {request.build_absolute_uri()}"

        client_ip, is_routable = get_client_ip(request)
        extra = {"client_ip": client_ip, "method": request.method.lower(), "url": request.build_absolute_uri()}

        logger_request.info(message, extra=extra)

        return response


class SignatureMiddleware:
    UUID_PATTERN = "[0-9a-f]{8}-[0-9a-f]{4}-[0-5][0-9a-f]{3}-[089ab][0-9a-f]{3}-[0-9a-f]{12}"
    PATH_PATTERNS = [
        # Balance
        "merchant/balance/project",
        "merchant/balance/([a-zA-Z0-9]+)",
        # Order
        "merchant/order",
        f"merchant/order/({UUID_PATTERN})/(external|internal)/",
        # Payout
        "merchant/payout",
        f"merchant/payout/({UUID_PATTERN})",
        # Services
        "merchant/service/order",
        "merchant/service/payout",
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: WSGIRequest):
        return self.get_response(request)

    def process_view(self, request, *args, **kwargs):
        is_matched = False
        part = request.path.removeprefix("/api/v1/").removesuffix("/")
        for pattern in self.PATH_PATTERNS:
            m = re.match(pattern, part)
            if m:
                is_matched = True
                break

        if not is_matched:
            return

        merchant_uuid: str | None = request.headers.get("merchant")
        logger_auth.debug(f"{merchant_uuid=}")
        if merchant_uuid:
            if not isinstance(merchant_uuid, UUID):
                try:
                    UUID(merchant_uuid, version=4)
                except ValueError:
                    return JsonResponse({"merchant": ["Unknown merchant"]}, status=400)

            request.merchant = get_object_or_none(Merchant, uuid=merchant_uuid)
            if not request.merchant:
                return JsonResponse({"merchant": ["Unknown merchant"]}, status=400)

            if not request.merchant.is_active:
                return JsonResponse({"merchant": ["Merchant is not activated"]}, status=403)

        else:
            return JsonResponse({"merchant": ["Unknown merchant"]}, status=400)

        if request.method == "GET":
            # Check expired
            created: str | None = request.GET.get("created")
            logger_auth.debug(f"{created=}")
            if created:
                created: datetime = parse(created)
                if created.replace(tzinfo=utc) > (datetime.utcnow() + timedelta(minutes=2)).replace(tzinfo=utc):
                    return JsonResponse({"created": ["Created must be greater than now UTC"]}, status=400)
            else:
                return JsonResponse({"created": ["Query params should contains 'created' in UTC"]}, status=400)

            data = request.GET.dict()

        elif request.method == "POST":
            raw_data = getattr(request, "_body", request.body)
            try:
                data = json.loads(raw_data, strict=False)
                logger_auth.debug(f"{data=}")
            except json.decoder.JSONDecodeError:
                return JsonResponse({"detail": "Wrong JSON"}, status=400)

        else:
            return HttpResponseNotAllowed("")

        signature1: str | None = request.headers.get("signature")
        signature2 = self._make_signature(request.merchant.secret, data)

        logger_auth.debug(f"{signature1=}")
        logger_auth.debug(f"{signature2=}")

        if signature1 != signature2:
            return JsonResponse({"signature": ["Wrong signature"]}, status=400)

    @staticmethod
    def _make_signature(secret: str | UUID, data: dict) -> str:
        if isinstance(secret, UUID):
            secret = str(secret)

        # Compile data for checking
        parts = []
        for k in sorted(data.keys()):
            if data[k]:
                if isinstance(data[k], (dict, list)):
                    parts.append(f"{k}={json.dumps(data[k])}")
                else:
                    parts.append(f"{k}={data[k]}")

        message = "|".join(parts)
        logger_auth.debug(f"{message=}")

        # Make signature
        mac = hmac.HMAC(secret.encode(), message.encode(), digestmod=sha512)
        result = mac.digest().hex()

        return result
