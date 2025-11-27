import base64
import json
import os
from hashlib import sha512

import uvicorn
from ecdsa import VerifyingKey
from fastapi import FastAPI
from starlette.requests import Request

PUBLIC_KEY_BASE64 = os.getenv("PUBLIC_KEY_BASE64")

app = FastAPI(debug=True)


@app.post("/callback", status_code=200)
async def process_callback(request: Request) -> str:
    data: dict = await request.json()
    message = make_message(data)

    signature_hex_base64 = request.headers.get("Signature", "")
    is_verified = verify(signature_hex_base64, message)

    if not is_verified:
        raise Exception()

    return "OK"


def make_message(data: dict) -> str:
    parts = []
    for k in sorted(data.keys()):
        if data[k] not in [None, ""]:
            if isinstance(data[k], (dict, list)):
                parts.append(f"{k}={json.dumps(data[k])}")
            else:
                parts.append(f"{k}={data[k]}")

    message = "|".join(parts)

    return message


def verify(signature_hex_base64: str, message: str) -> bool:
    verifying_key = VerifyingKey.from_pem(base64.b64decode(PUBLIC_KEY_BASE64).decode(), hashfunc=sha512)
    is_verified = verifying_key.verify(bytes.fromhex(signature_hex_base64), message.encode())

    return is_verified


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", workers=2)  # nosec: B104
