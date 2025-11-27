#!/usr/bin/env python
import base64
import hmac
import json
import os
from datetime import datetime
from hashlib import sha512
from typing import Any

import click
from ecdsa import VerifyingKey
from requests import request
from rich.console import Console
from rich.table import Table

SECRET = os.getenv("SECRET")
MERCHANT_ID = os.getenv("MERCHANT_ID")
BASE_URL = os.getenv("BASE_URL", "https://pay-form-online.com/api/v1/")

console = Console()


@click.group()
def cli() -> None:
    ...


def make_message(data: Any) -> str:
    if isinstance(data, dict):
        parts = []
        for k in sorted(data.keys()):
            if data[k]:
                if isinstance(data[k], (dict, list)):
                    parts.append(f"{k}={json.dumps(data[k])}")
                else:
                    parts.append(f"{k}={data[k]}")

        return "|".join(parts)
    else:
        return str(data)


def sign_message(message: str) -> str:
    mac = hmac.HMAC(SECRET.encode(), message.encode(), digestmod=sha512)
    signature_hex: str = mac.digest().hex()

    return signature_hex


def call_api(method: str, path: str, get_params: dict = None, data: dict = None) -> dict:
    if method == "GET":
        created_param = {"created": datetime.utcnow().isoformat()}
        if get_params:
            get_params.update(created_param)
        else:
            get_params = created_param

        message = make_message(get_params)

    elif method == "POST":
        if not data:
            data = {}

        message = make_message(data)

    else:
        raise ValueError(f"Unknown {method=}")

    signature = sign_message(message)
    headers = {"merchant": MERCHANT_ID, "signature": signature}

    if not path.endswith("/"):
        path += "/"

    response = request(method, f"{BASE_URL}{path}", params=get_params, json=data, headers=headers)
    if response.ok:
        return response.json()
    else:
        raise Exception(f"{response.status_code=} {response.text=}")


def create_table(title: str, columns: list[str]) -> Table:
    table = Table(title=title)
    for column in columns:
        table.add_column(column)

    return table


@cli.command()
def get_currencies() -> None:
    table = create_table("Currencies", ["Slug", "Name"])

    data = call_api("GET", "merchant/currency")

    for item in data["results"]:
        table.add_row(item["slug"], item["name"], style="bright_green")

    console.print(table)


@cli.command()
def get_balance_projects() -> None:
    table = create_table("Projects", ["Slug"])

    data = call_api("GET", "merchant/balance/project")

    for item in data["results"]:
        table.add_row(item["project"], style="bright_green")

    console.print(table)


@cli.command()
@click.option("-s", "--slug", "slug", required=True)
def get_balances(slug: str) -> None:
    table = create_table("Balances", ["Amount", "Currency"])

    data = call_api("GET", f"merchant/balance/{slug}")

    for item in data["results"]:
        table.add_row(item["amount"], item["currency"], style="bright_green")

    console.print(table)


@cli.command()
def get_order_services() -> None:
    columns = ["Id", "Method", "Method name", "Currencies", "Processing", "Image"]
    table = create_table("Orders", columns)

    data = call_api("GET", f"merchant/service/order")

    for item in data["results"]:
        row = []
        for field in columns:
            row.append(str(item[field.replace(" ", "_").lower()]))

        table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-i", "--id", "merchant_external_id", required=True)
@click.option("-s", "--service", "service", required=True)
@click.option("-a", "--amount", "amount", required=True)
@click.option("-c", "--currency", "currency", required=True)
@click.option("-cb", "--callback-url", "callback_url")
@click.option("-rs", "--redirect-url-success", "redirect_url_success")
@click.option("-rf", "--redirect-url-failed", "redirect_url_failed")
def create_order(**kwargs) -> None:
    columns = ["Id", "Merchant External ID", "Status", "Currency", "Amount"]
    table = create_table("Orders", columns)

    data = call_api("POST", f"merchant/order", data=kwargs)

    row = []
    for field in columns:
        row.append(data[field.replace(" ", "_").lower()])

    table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
def get_orders() -> None:
    columns = ["Id", "Merchant External ID", "Status", "Currency", "Amount", "Recalculated amount"]
    table = create_table("Orders", columns)

    data = call_api("GET", "merchant/order")

    for item in data["results"]:
        row = []
        for field in columns:
            row.append(item[field.replace(" ", "_").lower()])

        table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-i", "--id", "order_id", required=True)
def get_order_by_merchant_id(order_id: str) -> None:
    columns = ["Id", "Merchant External ID", "Status", "Currency", "Amount", "Recalculated amount"]
    table = create_table("Orders", columns)

    data = call_api("GET", f"merchant/order/{order_id}/external")

    row = []
    for field in columns:
        row.append(data[field.replace(" ", "_").lower()])

    table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-i", "--id", "order_id", required=True)
def get_order_by_id(order_id: str) -> None:
    columns = ["Id", "Merchant External ID", "Status", "Currency", "Amount", "Recalculated amount"]
    table = create_table("Orders", columns)

    data = call_api("GET", f"merchant/order/{order_id}/internal")

    row = []
    for field in columns:
        row.append(data[field.replace(" ", "_").lower()])

    table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
def get_payout_services() -> None:
    columns = ["Id", "Method", "Method name", "Project", "Currencies", "Processing", "Image", "Schema"]
    table = create_table("Orders", columns)

    data = call_api("GET", f"merchant/service/payout")

    for item in data["results"]:
        row = []
        for field in columns:
            row.append(str(item[field.replace(" ", "_").lower()]))

        table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-i", "--id", "merchant_external_id", required=True)
@click.option("-p", "--project", "project", required=True)
@click.option("-s", "--service", "service", required=True)
@click.option("-a", "--amount", "amount", required=True)
@click.option("-c", "--currency", "currency", required=True)
@click.option("-cb", "--callback-url", "callback_url")
def create_payout(**kwargs) -> None:
    columns = ["Id", "Merchant External ID", "Status", "Project", "Service", "Currency", "Amount"]
    table = create_table("Orders", columns)

    kwargs.update({"data": {"card": 1234123412341234, "phone": 79998887766, "name": "Ivan Ivanov"}})
    data = call_api("POST", f"merchant/order", data=kwargs)

    row = []
    for field in columns:
        row.append(str(data[field.replace(" ", "_").lower()]))

    table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-i", "--id", "payout_id", required=True)
def get_payout(payout_id: str) -> None:
    columns = ["Id", "Merchant External ID", "Status", "Project", "Service", "Currency", "Amount"]
    table = create_table("Payout", columns)

    data = call_api("GET", f"merchant/payout/{payout_id}")

    row = []
    for field in columns:
        row.append(str(data[field.replace(" ", "_").lower()]))

    table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
def get_payouts() -> None:
    columns = ["Id", "Merchant External ID", "Status", "Project", "Service", "Currency", "Amount"]
    table = create_table("Payouts", columns)

    data = call_api("GET", "merchant/payout")

    for item in data["results"]:
        row = []
        for field in columns:
            row.append(str(item[field.replace(" ", "_").lower()]))

        table.add_row(*row, style="bright_green")

    console.print(table)


@cli.command()
@click.option("-p", "--public-key", "public_key_base64", required=True)
@click.option("-s", "--sign", "signature_hex_base64", required=True)
@click.option("-m", "--message", "message", required=True)
def verify_signature(public_key_base64: str, signature_hex_base64: str, message: str) -> None:
    verifying_key = VerifyingKey.from_pem(base64.b64decode(public_key_base64).decode(), hashfunc=sha512)
    is_verified = verifying_key.verify(bytes.fromhex(signature_hex_base64), message.encode())

    print(f"{is_verified=}")


if __name__ == "__main__":
    cli()
