"""Самопроверка проекта по критериям ДЗ VPd02, запуск: python checks.py.

Проверки неинтерактивные. Сеть используется только там, где проверяется
живой ответ open.er-api.com, а файлы кэша проверок лежат во временной папке,
поэтому рабочий currency_rate.json не меняется.
"""
import contextlib
import inspect
import io
import os
import re
import shutil
import sys
import tempfile
import time
from unittest import mock

import requests

import api_client
import cli
import console
import currency
import storage

console.setup()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMP_DIR = tempfile.mkdtemp(prefix="vpd02_checks_")


def tmp_path(name: str) -> str:
    """Путь к отдельному файлу кэша для проверки."""
    return os.path.join(TMP_DIR, name)


def check_signature():
    sig = inspect.signature(currency.get_currency_rates)
    params = sig.parameters
    source = inspect.getsource(api_client)
    fstring = 'f"https://open.er-api.com/v6/latest/{base}"'
    ok = (list(params) == ["base"]
          and params["base"].annotation is str
          and sig.return_annotation is dict
          and fstring in source)
    detail = (f"параметры {list(params)}, аннотации base: {params['base'].annotation.__name__}, "
              f"возврат: {sig.return_annotation.__name__}, f-строка URL в api_client.py: {fstring in source}")
    return ok, detail


def check_live_response():
    data = currency.get_currency_rates("USD")
    rates = currency.get_rates_map(data)
    fields = {
        "result": data.get("result"),
        "base_code": data.get("base_code"),
        "time_last_update_utc": data.get("time_last_update_utc"),
        "time_next_update_utc": data.get("time_next_update_utc"),
        "rates.RUB": rates.get("RUB"),
        "rates.USD": rates.get("USD"),
    }
    ok = (fields["result"] == "success" and fields["base_code"] == "USD"
          and bool(fields["time_last_update_utc"]) and bool(fields["time_next_update_utc"])
          and isinstance(fields["rates.RUB"], float) and fields["rates.USD"] == 1)
    detail = ", ".join(f"{key}={value}" for key, value in fields.items())
    return ok, detail


def check_roundtrip():
    path = tmp_path("roundtrip.json")
    sample = {"USD": {"result": "success", "base_code": "USD", "rates": {"RUB": 82.397655}},
              "подпись": "проверка кириллицы"}
    storage.save_to_file(sample, path)
    back = storage.read_from_file(path)
    with open(path, encoding="utf-8") as file:
        raw = file.read()
    has_cyrillic = "подпись" in raw
    has_indent = '\n    "USD": {' in raw
    ok = back == sample and has_cyrillic and has_indent
    return ok, (f"ключи после чтения: {sorted(back)}, кириллица без \\u-экранирования: {has_cyrillic}, "
                f"отступ 4 пробела: {has_indent}")


def check_save_signatures():
    sig_save = inspect.signature(currency.save_to_file)
    sig_read = inspect.signature(currency.read_from_file)
    ok = (list(sig_save.parameters) == ["data", "path"]
          and sig_save.parameters["path"].default == "currency_rate.json"
          and list(sig_read.parameters)[0] == "path"
          and currency.save_to_file is storage.save_to_file
          and currency.read_from_file is storage.read_from_file)
    return ok, f"save_to_file{sig_save}, read_from_file{sig_read}"


def check_fresh_cache_no_network():
    path = tmp_path("fresh.json")
    data_first, source_first = currency.load_rates("USD", path=path, force=True)
    calls = {"count": 0}
    original = currency.get_currency_rates

    def counting(base):
        calls["count"] += 1
        return original(base)

    currency.get_currency_rates = counting
    try:
        mtime_before = os.path.getmtime(path)
        data_second, source_second = currency.load_rates("USD", path=path)
        mtime_after = os.path.getmtime(path)
    finally:
        currency.get_currency_rates = original
    ok = (source_first == "сеть" and source_second == "кэш" and calls["count"] == 0
          and mtime_before == mtime_after and data_first == data_second)
    return ok, (f"первый вызов: {source_first}, второй вызов: {source_second}, "
                f"обращений к сети при чтении кэша: {calls['count']}")


def check_stale_cache_refresh():
    path = tmp_path("stale.json")
    currency.load_rates("USD", path=path, force=True)
    old = time.time() - 25 * 3600
    os.utime(path, (old, old))
    calls = {"count": 0}
    original = currency.get_currency_rates

    def counting(base):
        calls["count"] += 1
        return original(base)

    currency.get_currency_rates = counting
    try:
        age_before = storage.cache_age_hours(path)
        _data, source = currency.load_rates("USD", path=path)
    finally:
        currency.get_currency_rates = original
    age_after = storage.cache_age_hours(path)
    ok = (age_before is not None and age_before > 24 and source == "сеть"
          and calls["count"] == 1 and age_after is not None and age_after < 24)
    return ok, (f"возраст файла до обновления {age_before:.2f} ч, источник {source}, "
                f"запросов к сети {calls['count']}, возраст файла после {age_after:.2f} ч")


def check_conversion_cache_equals_fresh():
    path = tmp_path("convert.json")
    usd_fresh, usd_fresh_source = currency.convert_amount("USD", "RUB", 100, path=path, force=True)
    usd_cache, usd_cache_source = currency.convert_amount("USD", "RUB", 100, path=path)
    eur_fresh, eur_fresh_source = currency.convert_amount("EUR", "GBP", 50, path=path, force=True)
    eur_cache, eur_cache_source = currency.convert_amount("EUR", "GBP", 50, path=path)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = cli.convert_command("USD", "RUB", 100, path=path)
    text = buffer.getvalue()
    has_format = bool(re.search(r"100 USD = \d+\.\d{4} RUB", text))
    ok = (usd_fresh_source == "сеть" and usd_cache_source == "кэш"
          and usd_fresh == usd_cache
          and eur_fresh_source == "сеть" and eur_cache_source == "кэш"
          and eur_fresh == eur_cache and code == 0 and has_format)
    return ok, (f"100 USD → RUB: свежий ответ {usd_fresh:.4f}, кэш {usd_cache:.4f}; "
                f"50 EUR → GBP: свежий ответ {eur_fresh:.4f}, кэш {eur_cache:.4f}; "
                f"строка CLI: {text.strip().splitlines()[0]}")


def check_code_validation():
    path = tmp_path("valid.json")
    data, _source = currency.load_rates("USD", path=path, force=True)
    rates = currency.get_rates_map(data)
    try:
        currency.ensure_code("ZZZ", rates)
        raised, message = False, "исключение не поднято"
    except currency.CurrencyCodeError as exc:
        raised, message = True, str(exc)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = cli.convert_command("USD", "ZZZ", 10, path=path)
    text = buffer.getvalue()
    ok = (raised and "ZZZ" in message and code == 1
          and "не найден в списке доступных" in text and "Traceback" not in text)
    return ok, f"кодов в словаре {len(rates)}, первая строка CLI: {text.strip().splitlines()[0]}"


def check_invalid_base():
    path = tmp_path("invalid_base.json")
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = cli.show_rates("ZZZ", path=path)
    text = buffer.getvalue()
    ok = code == 1 and "Причина" in text and "unsupported-code" in text and "Traceback" not in text
    return ok, text.strip()


def check_network_error():
    with mock.patch.object(api_client.requests, "get",
                           side_effect=requests.ConnectionError("тестовый обрыв")):
        try:
            api_client.get_latest_rates("USD")
            raised, message = False, "исключение не поднято"
        except api_client.CurrencyAPIError as exc:
            raised, message = True, str(exc)
    ok = raised and "сеть недоступна" in message and "ConnectionError" in message
    return ok, message


def check_modules():
    expected = {
        "api_client.py": ["get_latest_rates", "CurrencyAPIError"],
        "storage.py": ["save_to_file", "read_from_file", "cache_is_fresh"],
        "cli.py": ["def main(", "def interactive("],
        "currency.py": ["def get_currency_rates(", 'if __name__ == "__main__":'],
    }
    missing = []
    for name, needles in expected.items():
        full = os.path.join(BASE_DIR, name)
        if not os.path.exists(full):
            missing.append(name)
            continue
        with open(full, encoding="utf-8") as file:
            source = file.read()
        for needle in needles:
            if needle not in source:
                missing.append(f"{name}: {needle}")
    ok = not missing
    detail = ("модули api_client.py, storage.py, cli.py и currency.py на месте"
              if ok else f"не найдено: {missing}")
    return ok, detail


CHECKS = [
    ("1. Сигнатура get_currency_rates(base: str) -> dict и f-строка URL", check_signature),
    ("2. Живой ответ latest USD: пять ключевых полей", check_live_response),
    ("3. save_to_file и read_from_file: сигнатуры и круговорот данных", check_roundtrip),
    ("4. Свежий кэш читается без обращения к сети", check_fresh_cache_no_network),
    ("5. Кэш старше 24 часов обновляется запросом к API", check_stale_cache_refresh),
    ("6. Конвертация USD→RUB и EUR→GBP: кэш и свежий ответ совпадают",
     check_conversion_cache_equals_fresh),
    ("7. Валидация кода валюты: сообщение вместо стектрейса", check_code_validation),
    ("8. Невалидная база ZZZ: сообщение вместо стектрейса", check_invalid_base),
    ("9. Обрыв сети: CurrencyAPIError с причиной", check_network_error),
    ("10. Модули api_client.py, storage.py, cli.py и точка входа currency.py", check_modules),
]


def main() -> int:
    print("Самопроверка ДЗ VPd02 «Документация + форматы данных»\n")
    passed = 0
    for title, func in CHECKS:
        try:
            ok, detail = func()
        except Exception as exc:  # проверка не должна ронять весь прогон
            ok, detail = False, f"исключение {type(exc).__name__}: {exc}"
        passed += int(ok)
        print(f"[{'OK  ' if ok else 'FAIL'}] {title}\n       {detail}")
    print(f"\nИтог: пройдено {passed} из {len(CHECKS)} проверок")
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
