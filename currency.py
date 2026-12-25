"""Конвертер валют open.er-api.com: функции в том виде, как их требует ДЗ VPd02.

Запрос к API выполняет api_client.py, файл кэша обслуживает storage.py,
интерфейс живёт в cli.py. Собственная точка входа файла запускает то же
меню, что и main.py.
"""
import os

from api_client import CurrencyAPIError, get_latest_rates
from storage import (CACHE_PATH, CACHE_TTL_HOURS, cache_age_hours, cache_is_fresh,
                     read_from_file, save_to_file)

FAVORITE_CURRENCIES = ["USD", "EUR", "GBP", "RUB"]
SHOW_CODES = ["RUB", "EUR", "GBP"]
RATES_FIELDS = ("conversion_rates", "rates")


class CurrencyCodeError(Exception):
    """Код валюты отсутствует в словаре курсов ответа."""


def get_currency_rates(base: str) -> dict:
    """GET https://open.er-api.com/v6/latest/{base} и возврат dict ответа."""
    return get_latest_rates(base)


def get_rates_map(data: dict) -> dict:
    """Словарь курсов из ответа.

    Платный API exchangerate-api отдаёт ключ conversion_rates, бесплатный
    open.er-api.com отдаёт rates с тем же содержимым.
    """
    for field in RATES_FIELDS:
        rates = data.get(field)
        if isinstance(rates, dict) and rates:
            return rates
    return {}


def ensure_code(code: str, rates: dict) -> str:
    """Проверить код валюты по ключам словаря курсов и вернуть его в верхнем регистре."""
    code = (code or "").strip().upper()
    if code in rates:
        return code
    available = ", ".join(sorted(rates)[:10])
    raise CurrencyCodeError(
        f"код валюты «{code}» не найден в списке доступных, кодов в словаре {len(rates)}, "
        f"первые из них: {available}")


def read_cache(path: str = CACHE_PATH) -> dict:
    """Прочитать кэш и вернуть словарь «код базы → ответ API»."""
    if not os.path.exists(path):
        return {}
    try:
        data = read_from_file(path)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_rates(base: str, path: str = CACHE_PATH,
               max_age_hours: float = CACHE_TTL_HOURS,
               force: bool = False) -> tuple[dict, str]:
    """Ответ API по базовой валюте и источник данных.

    Файл кэша моложе max_age_hours часов и содержит запись по этой базе,
    значит данные берутся из файла. Иначе выполняется запрос к API, а запись
    обновляется в файле.
    """
    code = (base or "").strip().upper()
    cache = read_cache(path)
    cached = cache.get(code)
    if not force and isinstance(cached, dict) and cache_is_fresh(path, max_age_hours):
        return cached, "кэш"
    data = get_currency_rates(code)
    cache[code] = data
    save_to_file(cache, path)
    return data, "сеть"


def convert_amount(from_code: str, to_code: str, amount: float,
                   path: str = CACHE_PATH, max_age_hours: float = CACHE_TTL_HOURS,
                   force: bool = False) -> tuple[float, str]:
    """Пересчитать сумму из одной валюты в другую и вернуть результат с источником.

    Курс берётся по базовой валюте from_code, поэтому один запрос к API
    закрывает перевод в любую валюту из словаря курсов.
    """
    data, source = load_rates(from_code, path=path, max_age_hours=max_age_hours, force=force)
    rates = get_rates_map(data)
    if not rates:
        raise CurrencyAPIError(f"в ответе по базе {from_code} нет словаря курсов")
    target = ensure_code(to_code, rates)
    return float(amount) * float(rates[target]), source


if __name__ == "__main__":
    from cli import main

    raise SystemExit(main())
