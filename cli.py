"""Интерфейс конвертера валют: интерактивное меню и флаги командной строки.

Модуль выделен по требованию среднего уровня ДЗ VPd02 (пункт 7).
Флаги: --rates CODE, --convert FROM TO AMOUNT, --update [CODE], --help.
"""
import sys
from typing import Optional

import console
import currency
from api_client import CurrencyAPIError
from storage import CACHE_PATH, CACHE_TTL_HOURS, cache_age_hours

console.setup()

MENU = """
Меню конвертера валют open.er-api.com:
  1 — Курсы базовой валюты (RUB, EUR, GBP)
  2 — Конвертер суммы
  3 — Обновить кэш по избранным валютам
  0 — Выход
"""

HELP = """Конвертер валют open.er-api.com, ДЗ VPd02.

Запуск без аргументов открывает меню с пунктами 1, 2, 3, 0.
  python main.py --rates USD             курсы USD к RUB, EUR, GBP, кэш живёт 24 часа
  python main.py --convert USD RUB 100   перевод суммы, 4 знака после запятой
  python main.py --update                обновить кэш по USD, EUR, GBP, RUB
  python main.py --update USD            принудительно обновить одну базовую валюту
  python main.py --help                  эта справка
  python checks.py                       самопроверка по критериям задания
"""


def describe_source(source: str, path: str = CACHE_PATH) -> str:
    """Строка об источнике данных: кэш с возрастом файла или свежий ответ сети."""
    if source == "кэш":
        age = cache_age_hours(path)
        age_text = "неизвестен" if age is None else f"{age:.2f} ч"
        return f"источник: кэш, возраст файла {age_text}"
    return "источник: свежий ответ open.er-api.com"


def show_rates(base: str, path: str = CACHE_PATH, max_age_hours: float = CACHE_TTL_HOURS,
               force: bool = False) -> int:
    """Напечатать курсы RUB, EUR, GBP для базовой валюты и вернуть код выхода."""
    try:
        data, source = currency.load_rates(base, path=path, max_age_hours=max_age_hours, force=force)
    except CurrencyAPIError as exc:
        print(f"Ошибка запроса курсов. Причина: {exc}")
        return 1
    rates = currency.get_rates_map(data)
    base_code = data.get("base_code", (base or "").strip().upper())
    print(f"Базовая валюта: {base_code}, данные от {data.get('time_last_update_utc', 'нет данных')}")
    print(f"Следующее обновление: {data.get('time_next_update_utc', 'нет данных')}")
    print(describe_source(source, path))
    for code in currency.SHOW_CODES:
        rate = rates.get(code)
        if rate is None:
            print(f"  {code} — кода нет в ответе сервиса")
            continue
        print(f"  1 {base_code} = {rate:.4f} {code}")
    print(f"Кодов валют в словаре курсов: {len(rates)}")
    return 0


def parse_amount(text: str) -> Optional[float]:
    """Преобразовать введённую сумму в float, запятая тоже годится."""
    cleaned = (text or "").strip().replace(",", ".").replace(" ", "")
    try:
        amount = float(cleaned)
    except ValueError:
        print(f"Ошибка ввода. Причина: «{(text or '').strip()}» не является числом")
        return None
    if amount < 0:
        print("Ошибка ввода. Причина: сумма меньше нуля")
        return None
    return amount


def convert_command(from_code: str, to_code: str, amount: float,
                    path: str = CACHE_PATH, max_age_hours: float = CACHE_TTL_HOURS,
                    force: bool = False) -> int:
    """Пересчитать сумму, напечатать результат с четырьмя знаками и вернуть код выхода."""
    try:
        result, source = currency.convert_amount(
            from_code, to_code, amount, path=path, max_age_hours=max_age_hours, force=force)
    except (CurrencyAPIError, currency.CurrencyCodeError) as exc:
        print(f"Ошибка конвертации. Причина: {exc}")
        return 1
    from_text = (from_code or "").strip().upper()
    to_text = (to_code or "").strip().upper()
    print(f"{amount:g} {from_text} = {result:.4f} {to_text}")
    print(describe_source(source, path))
    return 0


def update_favorites(path: str = CACHE_PATH) -> int:
    """Обновить кэш по всем валютам из FAVORITE_CURRENCIES, запрос к API для каждой."""
    exit_code = 0
    for base in currency.FAVORITE_CURRENCIES:
        try:
            data, _source = currency.load_rates(base, path=path, force=True)
        except CurrencyAPIError as exc:
            print(f"{base}: ошибка. Причина: {exc}")
            exit_code = 1
            continue
        rates = currency.get_rates_map(data)
        print(f"{base}: кэш обновлён, кодов в словаре {len(rates)}, RUB = {rates.get('RUB', 'нет в ответе')}")
    return exit_code


def menu_rates() -> None:
    """Пункт 1: курсы для введённой базовой валюты."""
    show_rates(input("Код базовой валюты, например USD: "))


def menu_convert() -> None:
    """Пункт 2: конвертер суммы."""
    from_code = input("Из валюты, например USD: ")
    to_code = input("В валюту, например RUB: ")
    amount = parse_amount(input("Сумма: "))
    if amount is None:
        return
    convert_command(from_code, to_code, amount)


def menu_update() -> None:
    """Пункт 3: принудительное обновление кэша по избранным валютам."""
    update_favorites()


def interactive() -> int:
    """Интерактивное меню с пунктами 1, 2, 3, 0."""
    actions = {"1": menu_rates, "2": menu_convert, "3": menu_update}
    while True:
        print(MENU)
        try:
            choice = input("Выберите пункт: ").strip()
        except EOFError:
            print()
            return 0
        if choice == "0":
            print("Выход из программы")
            return 0
        action = actions.get(choice)
        if action is None:
            print(f"Неизвестный пункт меню: «{choice}»")
            continue
        action()


def main(argv=None) -> int:
    """Точка входа CLI: разбор флагов или интерактивное меню."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("--help", "-h"):
        print(HELP)
        return 0
    if args and args[0] == "--rates":
        if len(args) < 2:
            print("Причина: после --rates не указан код валюты")
            return 1
        return show_rates(args[1])
    if args and args[0] == "--update":
        if len(args) < 2:
            return update_favorites()
        return show_rates(args[1], force=True)
    if args and args[0] == "--convert":
        if len(args) < 4:
            print("Причина: формат вызова --convert FROM TO AMOUNT, например --convert USD RUB 100")
            return 1
        amount = parse_amount(args[3])
        if amount is None:
            return 1
        return convert_command(args[1], args[2], amount)
    if args:
        print(f"Неизвестный аргумент: {args[0]}. Справка: python main.py --help")
        return 1
    return interactive()
