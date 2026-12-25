"""Файловое хранилище кэша курсов currency_rate.json.

Модуль выделен по требованию среднего уровня ДЗ VPd02 (пункт 7): запись,
чтение и определение возраста файла кэша.
"""
import json
import os
import time
from typing import Optional

CACHE_PATH = "currency_rate.json"
CACHE_TTL_HOURS = 24


def save_to_file(data: dict, path: str = CACHE_PATH) -> str:
    """Записать словарь в JSON-файл с UTF-8, ensure_ascii=False и indent=4."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)
    return path


def read_from_file(path: str = CACHE_PATH) -> dict:
    """Прочитать JSON-файл кэша и вернуть словарь."""
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def cache_age_hours(path: str = CACHE_PATH) -> Optional[float]:
    """Возраст файла кэша в часах или None, если файла нет."""
    try:
        age_seconds = time.time() - os.path.getmtime(path)
    except OSError:
        return None
    return max(0.0, age_seconds / 3600.0)


def cache_is_fresh(path: str = CACHE_PATH, max_age_hours: float = CACHE_TTL_HOURS) -> bool:
    """True, если файл кэша существует и моложе max_age_hours часов."""
    age = cache_age_hours(path)
    return age is not None and age < max_age_hours
