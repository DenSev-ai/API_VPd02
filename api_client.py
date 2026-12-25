"""HTTP-клиент open.er-api.com: запрос последних курсов валют.

Модуль выделен по требованию среднего уровня ДЗ VPd02 (пункт 7).
Остальные модули проекта обращаются к сети только через get_latest_rates.
"""
import requests

DEFAULT_TIMEOUT = 10


class CurrencyAPIError(Exception):
    """Ошибка обращения к open.er-api.com с текстом, понятным пользователю."""


def get_latest_rates(base: str, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """Вернуть dict ответа GET https://open.er-api.com/v6/latest/{base}.

    Сетевая ошибка, статус не 200 или поле result, отличное от success,
    превращаются в CurrencyAPIError с причиной на русском языке.
    """
    base = (base or "").strip().upper()
    if not base:
        raise CurrencyAPIError("код базовой валюты не введён")
    url = f"https://open.er-api.com/v6/latest/{base}"
    try:
        response = requests.get(url, timeout=timeout)
    except requests.RequestException as exc:
        raise CurrencyAPIError(
            f"сеть недоступна, запрос к {url} не выполнен ({type(exc).__name__})") from exc
    if response.status_code != 200:
        reason = response.reason or "описание отсутствует"
        raise CurrencyAPIError(
            f"статус {response.status_code} на запросе {url}, причина: {reason}")
    try:
        data = response.json()
    except ValueError as exc:
        raise CurrencyAPIError(
            f"ответ сервиса на {url} не разобран как JSON ({type(exc).__name__})") from exc
    if data.get("result") != "success":
        error_type = data.get("error-type", "не указан")
        raise CurrencyAPIError(
            f"код валюты «{base}» не поддерживается сервисом ({error_type})")
    if "rates" not in data and "conversion_rates" not in data:
        raise CurrencyAPIError(
            f"в ответе сервиса нет словаря курсов, base_code: {data.get('base_code')}")
    return data
