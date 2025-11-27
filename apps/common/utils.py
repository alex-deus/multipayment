import base64
import json
import logging
from hashlib import sha512
from typing import Any

from ecdsa import SigningKey

from apps.order.models import Config

__all__ = ["get_object_or_none", "make_signature"]

logger = logging.getLogger("django.request")


def get_object_or_none(model: Any, *args, **kwargs) -> Any:
    try:
        return model.objects.get(*args, **kwargs)
    except model.DoesNotExist:
        return
    except Exception as e:
        raise e


def make_signature(data: dict) -> str:
    # Make message
    parts = []
    for k in sorted(data.keys()):
        if data[k] not in [None, ""]:
            if isinstance(data[k], (dict, list)):
                parts.append(f"{k}={json.dumps(data[k])}")
            else:
                parts.append(f"{k}={data[k]}")
    message = "|".join(parts)

    # Make signature
    config: Config = Config.get_solo()
    private_key = SigningKey.from_pem(base64.b64decode(config.callback_private_key_base64).decode())
    signing_data = message.encode()
    signature = private_key.sign(signing_data, hashfunc=sha512)
    signature_hex: str = signature.hex()

    return signature_hex
