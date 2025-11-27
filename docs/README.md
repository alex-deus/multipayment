# Использование
## Зависимости
```shell
pip install -r requirements.txt
```

## CLI
```shell
export SECRET=...  # Выдается администратором
export MERCHANT_ID=...  # Выдается администратором

./cli.py --help
```

## Обработка callback
```shell
expoer PUBLIC_KEY_BASE64=...  # Выдается администратором

python server.py
```

# Аутентификация
Необходимо получить у администраторов
- `merchant_id` (тип UUID4), который необходимо добавить в headers в поле `merchant`
- `secret` (тип UUID4), с помощью которого нужно выполнять подпись данных запроса; полученную подпись необходимо добавить в headers в поле `signature`

## Подпись запросов
### Подпись данных
```python
import os
import hmac
from hashlib import sha512

SECRET = os.getenv("SECRET")


def make_signature(message: str) -> str:
  mac = hmac.HMAC(SECRET.encode(), message.encode(), digestmod=sha512)
  signature: str = mac.digest().hex()

  return signature
```

### GET запрос
- необходимо добавить переменную `created` в параметры GET запрос, значением которого является `datetime` UTC в ISO формате;
- выполнить подпись (`make_signature(<значение поля created>)`) и добавить получившиеся значение в headers в переменную `signature`

### POST запрос
- сформировать данные для подписи:
```python
import json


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
```
- подписать данные `make_message(<данные запроса>)` и добавить получившиеся значение в headers в переменную `signature`

# Заявки
## Создание
- получите доступные сервисы: `GET /api/v1/merchant/service/order/`
- получите доступные валюты: `GET /api/v1/merchant/currency/`
- заполните данные:
```json
{
  "service": <ID сервиса>,
  "amount": <сумма заявки>,
  "currency": "<slug валюты>",
  "callback_url": "<URL для получения уведомлений>",
  "merchant_external_id": "<уникальный ID в вашей системе>",
  "redirect_url_success": "https://merchant.com/success",
  "redirect_url_failed": "https://merchant.com/failed"
}
```
- выполните запрос `POST <данные из шага выше> /api/v1/merchant/order/`

## Получение данных одной заявки
### По ID
`GET /api/v1/merchant/order/<ID заявки>/internal/`

### По ID в системе мерчанта
`GET /api/v1/merchant/order/<уникальный ID в вашей системе>/external/`

## Получение списка
`GET /api/v1/merchant/order/`

# Баланс
## Список проектов
`GET /api/v1/balance/project/` - список доступных вам проектов

## Запрос баланса для проекта
`GET /api/v1/balance/<один из проектов с шага выше>/`

# Выплаты
## Создание
- получите доступные сервисы, валюты для них и схема данных для выплаты: `GET /api/v1/merchant/service/payout/`
- заполните данные:
```json
{
    "amount": <сумма выплаты>,
    "currency": "<slug валюты из шага выше>",
    "data": {<заполненная схема данных>},
    "merchant_external_id": "<уникальный ID в вашей системе>",
    "project": <ID проекта с шага выше>,
    "callback_url": "<URL для получения уведомлений>"
}
```
- выполните запрос `POST {<данные с шага выше>} /api/v1/merchant/payout/`

## Запрос данных одной выплаты
`GET /api/v1/merchant/payout/<ID выплаты>`

## Получение списка
`GET /api/v1/merchant/payout/`