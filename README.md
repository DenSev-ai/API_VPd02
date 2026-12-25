# ДЗ VPd02 «Документация + форматы данных»

Урок: <https://university.zerocoder.ru/pl/teach/control/lesson/view?id=349871444>

Трек — средний уровень плюс обязательный минимум. Живой прогон выполнен 25.12.2026.

## Что сделано

- Скрипт `currency.py` собран по заданию и содержит `get_currency_rates(base: str) -> dict`, `save_to_file(data, path="currency_rate.json")`, `read_from_file(path)` и точку входа `if __name__ == "__main__":`.
- Запрос к API вынесен в `api_client.py`, файл кэша обслуживает `storage.py`, меню и флаги командной строки живут в `cli.py` — это пункт 7 среднего уровня.
- Кэш `currency_rate.json` живёт 24 часа и хранит ответы по базам USD, EUR, GBP, RUB, запись идёт с `ensure_ascii=False` и `indent=4`.
- Конвертер суммы печатает результат с четырьмя знаками после запятой, коды валют сверяются со словарём курсов из ответа.
- Самопроверка `checks.py` закрывает критерии приёмки и печатает «пройдено 10 из 10 проверок».

Стек — Python 3.12.10, requests 2.34.2. Проверка чистого окружения выполнена в `venv` проекта.

## Ключевые поля ответа latest

Документация open.er-api.com описывает бесплатный endpoint `GET https://open.er-api.com/v6/latest/{base}`, ответ приходит в JSON. Ниже пять ключевых полей из живого ответа по базе USD от 25.12.2026.

| Поле | Значение в ответе | Смысл |
| --- | --- | --- |
| `base_code` | `USD` | код базовой валюты запроса |
| `time_last_update_utc` | `Fri, 25 Dec 2026 00:02:31 +0000` | время последнего обновления курсов |
| `time_next_update_utc` | `Sat, 26 Dec 2026 00:30:21 +0000` | время следующего обновления, курсы меняются раз в сутки |
| `rates.RUB` | `82.397655` | рублей за один доллар |
| `rates.USD` | `1` | базовая валюта в собственном словаре курсов |

В задании словарь курсов назван `conversion_rates`, так его отдаёт платный `v6.exchangerate-api.com`. Бесплатный `open.er-api.com` кладёт тот же словарь в ключ `rates`, и `currency.get_rates_map` читает оба ключа. Остальные поля ответа — `result`, `provider`, `documentation`, `terms_of_use`, `time_last_update_unix`, `time_next_update_unix`, `time_eol_unix`. В словаре 166 кодов валют.

## Дерево репозитория

```
main.py                    точка входа python main.py, разбор флагов и меню
currency.py                обязательные функции задания и точка входа файла
api_client.py              GET к open.er-api.com, исключение CurrencyAPIError
storage.py                 save_to_file, read_from_file, возраст и свежесть кэша
cli.py                     меню 1/2/3/0, флаги --rates, --convert, --update, --help
console.py                 UTF-8 при перенаправлении stdout и stderr
checks.py                  самопроверка по десяти критериям задания
currency_rate.json         кэш ответов по базам USD, EUR, GBP, RUB после прогона
requirements.txt           requests 2.34.2
.gitignore                 venv, __pycache__, .env
docs/console_output.txt    прогон флагов CLI и самопроверки
docs/menu_demo.txt         прогон интерактивного меню с поданным вводом
```

## Порядок запуска

```
python -m venv venv
venv\Scripts\pip install -r requirements.txt
python main.py --help
python main.py --rates USD
python main.py --convert USD RUB 100
python currency.py
python checks.py
```

`python currency.py` и `python main.py` открывают одно и то же меню с пунктами 1, 2, 3, 0. Пункты 1 и 2 ждут ввода, пункт 3 обновляет кэш по четырём избранным валютам. Ключ API не нужен, endpoint latest бесплатный. Самопроверка `checks.py` работает без ввода и требует только доступной сети, файлы проверок создаются во временной папке и рабочий кэш не меняют.

## Чем закрыт каждый пункт задания

| Требование задания | Что сделано | Что получено |
| --- | --- | --- |
| База. Выписать 5 ключевых полей ответа latest | раздел «Ключевые поля ответа latest» и проверка 2 в `checks.py` | `base_code`, `time_last_update_utc`, `time_next_update_utc`, `rates.RUB`, `rates.USD` из живого ответа |
| База. `get_currency_rates(base: str) -> dict` с GET по f-строке | `currency.get_currency_rates` вызывает `api_client.get_latest_rates`, URL собран f-строкой | сигнатура `(base: str) -> dict`, f-строка найдена проверкой 1 |
| База. Проверка `status_code == 200`, иначе человеко-читаемая ошибка | три исхода в `api_client.get_latest_rates` плюс проверка поля `result` | «код валюты «ZZZ» не поддерживается сервисом (unsupported-code)», код возврата 1 |
| База. Возврат dict, без лишних `I` и пробелов | `get_currency_rates` возвращает `data` из `response.json()` | проверка 2 получает словарь из 166 курсов |
| База. Точка входа `if __name__ == "__main__":` | блок в конце `currency.py` открывает меню | `python currency.py --rates USD` печатает курсы |
| База. Кэш `save_to_file(data, path="currency_rate.json")` и `read_from_file(path)` | функции в `storage.py`, их же импортирует `currency.py` | проверка 3 сверяет сигнатуры и круговорот данных |
| База. `json.dump(..., ensure_ascii=False, indent=4)`, UTF-8 | запись в `storage.save_to_file` | кириллица в файле без `\u`-экранирования, отступ 4 пробела |
| База. Мини-CLI, ввод базы и вывод курсов RUB, EUR, GBP | пункт 1 меню, флаг `--rates` | `1 USD = 82.3977 RUB`, `0.9343 EUR`, `0.7823 GBP` |
| База. Файл моложе 24 часов читается из кэша, иначе обновляется | `currency.load_rates` и `storage.cache_is_fresh` | проверки 4 и 5, «источник: кэш» против «источник: свежий ответ» |
| Средний. Конвертер суммы с 4 знаками | `currency.convert_amount`, `cli.convert_command` | `100 USD = 8239.7655 RUB`, `50 EUR = 41.8573 GBP` |
| Средний. Валидация кодов по `conversion_rates.keys()` | `currency.ensure_code` сверяет код со словарём курсов | проверка 7, сообщение и список первых кодов |
| Средний. Модули `api_client.py`, `storage.py`, `cli.py` | три модуля, `currency.py` и `main.py` остаются тонкими входами | проверка 10 |
| Критерий. Запуск в чистом окружении `venv` и `requests` | окружение создано в проекте, зависимости из `requirements.txt` | `venv\Scripts\python checks.py`, итог 10 из 10 |
| Критерий. Конвертация USD→RUB и EUR→GBP одинакова для кэша и свежего ответа | проверка 6 сравнивает значения из двух режимов | `8239.7655` и `41.8573` совпали в обоих режимах |
| Критерий. Ошибки не падают стектрейсом | `CurrencyAPIError` и `CurrencyCodeError` ловятся в `cli.py` | проверки 7, 8, 9 |
| Формат сдачи. GitHub-репозиторий | публикация в <https://github.com/DenSev-ai/API_VPd02> | один коммит в ветке `main` |

## Результаты прогона

Живой прогон от 25.12.2026, полные тексты лежат в `docs/console_output.txt` и `docs/menu_demo.txt`. Самопроверка вернула код 0 и итог «пройдено 10 из 10 проверок», тот же итог получен из `venv` проекта.

```
$ python main.py --rates USD
Базовая валюта: USD, данные от Fri, 25 Dec 2026 00:02:31 +0000
Следующее обновление: Sat, 26 Dec 2026 00:30:21 +0000
источник: свежий ответ open.er-api.com
  1 USD = 82.3977 RUB
  1 USD = 0.9343 EUR
  1 USD = 0.7823 GBP
Кодов валют в словаре курсов: 166

$ python main.py --convert USD RUB 100
100 USD = 8239.7655 RUB
источник: кэш, возраст файла 0.00 ч

$ python main.py --convert EUR GBP 50
50 EUR = 41.8573 GBP
источник: свежий ответ open.er-api.com

$ python main.py --rates ZZZ
Ошибка запроса курсов. Причина: код валюты «ZZZ» не поддерживается сервисом (unsupported-code)
```

Факты прогона

| Проверка | Результат |
| --- | --- |
| Ответ latest по USD | HTTP 200, `result` = `success`, 166 кодов, обновление `Fri, 25 Dec 2026 00:02:31 +0000` |
| Курсы из ответа по USD | RUB 82.397655, EUR 0.934272, GBP 0.782334 |
| Кэш `currency_rate.json` | четыре базы EUR, GBP, RUB, USD, файл 22 550 байт, 166 кодов в каждой базе |
| Курсы из кэша | EUR к RUB 88.21813, EUR к GBP 0.837145, GBP к RUB 105.239439 |
| Повторный `--rates USD` | «источник: кэш, возраст файла 0.00 ч», обращений к сети 0 |
| Файл старше 24 часов | дата сдвинута на 25 часов назад, кэш обновлён одним запросом, источник «сеть» |
| 100 USD → RUB | 8239.7655 в обоих режимах |
| 50 EUR → GBP | 41.8573 в обоих режимах |
| Код ZZZ в конвертере | «код валюты «ZZZ» не найден в списке доступных, кодов в словаре 166, первые из них: AED, AFN, ALL, AMD, ANG», код возврата 1 |
| База ZZZ | HTTP 200 с `result` = `error`, `error-type` = `unsupported-code`, сообщение без стектрейса |
| Обрыв сети | подмена `requests.get` на `ConnectionError` даёт `CurrencyAPIError` с текстом «сеть недоступна…» |
| Чистое окружение | `venv` с одним пакетом requests 2.34.2, самопроверка 10 из 10 |

## Выводы по уроку

1. Бесплатный `open.er-api.com/v6/latest/USD` отдал HTTP 200 и словарь `rates`, а поле `conversion_rates` из задания и снимков документации относится к платному `v6.exchangerate-api.com`. Код читает оба ключа, поэтому работает с каждым из двух сервисов одинаково.
2. Невалидный код базы `ZZZ` приходит с кодом 200 и телом `{"result": "error", "error-type": "unsupported-code"}`. Одной проверки `status_code == 200` не хватает, поэтому `api_client.get_latest_rates` дополнительно смотрит поле `result` — наблюдение из VPd01 подтвердилось на втором сервисе.
3. Время `time_last_update_utc` и `time_next_update_utc` расходится на сутки с небольшим, курсы обновляются раз в сутки. Срок жизни кэша 24 часа совпадает с этим расписанием.
4. Ответ latest весит около 5,5 КБ и содержит 166 кодов. Четыре базы в одном `currency_rate.json` дали файл 22 550 байт. Ключ внешнего словаря — код валюты, значение — целый ответ API.
5. Кэш по базе `from_code` закрывает перевод в любую валюту из словаря курсов, поэтому конвертер суммы тратит один запрос на весь набор пар этой базы. В прогоне 25.12 перевод EUR→GBP один раз сходил в сеть за базой EUR, а повторный перевод в тот же день обошёлся кэшем.

## Что сдаётся

Репозиторий <https://github.com/DenSev-ai/API_VPd02>, ветка `main`, один коммит. Внутри код `main.py`, `currency.py`, `api_client.py`, `storage.py`, `cli.py`, `console.py`, `checks.py`, кэш `currency_rate.json` после живого прогона, список зависимостей `requirements.txt`, `README.md` и два файла прогонов в `docs/`. Скриншоты не прикладываются, формат сдачи допускает ссылку на репозиторий.
