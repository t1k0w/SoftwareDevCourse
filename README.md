# Крестики-нолики

Простая консольная игра в крестики-нолики на Python 3. Можно играть вдвоём или против компьютера.

Нужен Python 3.10 или новее.

## Подготовка окружения

```bash
git clone https://github.com/t1k0w/SoftwareDevCourse.git
cd SoftwareDevCourse
python3 -m venv .venv
. .venv/bin/activate
make install
```

`make install` ставит инструменты из `requirements-dev.txt` (pytest, ruff, build). Версии в файле
зафиксированы, поэтому локально и в CI используются одни и те же.

## Запуск

```bash
make run
```

Без make: `python3 -m tictactoe`.

## Настройки

Настройки задаются переменными окружения. Пример со всеми переменными лежит в `.env.example`:

```bash
cp .env.example .env   # make run подхватит .env сам
```

| Переменная | По умолчанию | Что задаёт |
|---|---|---|
| `TICTACTOE_DB` | `tictactoe.db` | файл базы SQLite с результатами партий |
| `TICTACTOE_LOG_LEVEL` | `INFO` | уровень логов: DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `TICTACTOE_LOG_FILE` | `tictactoe.log` | файл лога |
| `TICTACTOE_LOG_MAX_KB` | `1024` | размер файла лога, после которого он ротируется |
| `TICTACTOE_LOG_BACKUPS` | `3` | сколько старых файлов лога хранить |

Настройки проверяются при старте. Если значение неверное, игра не запускается, называет
переменную и выходит с кодом 2:

```text
$ TICTACTOE_LOG_LEVEL=LOUD python3 -m tictactoe
Ошибка конфигурации:
TICTACTOE_LOG_LEVEL: допустимые значения DEBUG, INFO, WARNING, ERROR, CRITICAL, получено 'LOUD'
```

## Логи

Каждое событие записывается в `tictactoe.log` одной строкой JSON:

```json
{"ts": "2026-12-07T18:41:18.417Z", "level": "info", "service": "tictactoe", "version": "0.3.0", "event": "game_finished", "game_id": "4f0c1a9b2d3e", "winner": "X", "moves": 7, "duration_ms": 18250}
```

- `ts` - время в UTC с миллисекундами.
- `game_id` связывает все события одной партии.
- Уровни: `debug` - каждый ход; `info` - начало и конец партии, запуск и выход;
  `critical` - игра упала, в поле `error` записан traceback.
- Когда файл дорастает до `TICTACTOE_LOG_MAX_KB`, он ротируется: старые копии называются
  `tictactoe.log.1`, `.2` и так далее, лишние удаляются.

Посмотреть результаты партий из лога:

```bash
grep '"event": "game_finished"' tictactoe.log
```

## Результаты партий и миграции

Каждая законченная партия сохраняется в базу SQLite (`TICTACTOE_DB`). Статистика:

```bash
make stats            # или: python3 -m tictactoe --stats
```

Схема базы меняется только миграциями из `tictactoe/migrations/`. Каждая миграция - это SQL-файл
`NNN_short_name.sql`, номер задаёт порядок. Программа ведёт таблицу `schema_migrations` и записывает
туда каждую применённую миграцию, поэтому каждая выполняется один раз. При запуске игра сама
применяет новые миграции. На пустой базе выполняются все по порядку, и получается нужная схема.

```bash
make migrate          # применить новые миграции
make migrate-status   # [x] применена, [ ] нет
python3 -m tictactoe.migrate --check   # код 1, если есть неприменённые
```

- Миграция выполняется в одной транзакции вместе с записью в `schema_migrations`. Если в ней ошибка,
  база остаётся как была.
- Перед изменением базы, в которой уже есть данные, сохраняется копия `<база>.bak-<время>`.
- Запросы в коде перечисляют колонки явно (без `SELECT *`), поэтому новые колонки старый код не ломают.

Как добавить миграцию: создать файл со следующим номером, например
`tictactoe/migrations/002_add_something.sql`. Уже применённые файлы не менять: изменение схемы - это
всегда новый файл.

## Установка

```bash
pip install .
tictactoe
```

## Команды make

| Команда | Что делает |
|---|---|
| `make run` | запускает игру |
| `make stats` | показывает статистику партий |
| `make migrate` | применяет новые миграции |
| `make migrate-status` | показывает, какие миграции применены |
| `make test` | запускает тесты |
| `make lint` | проверяет код линтером ruff |
| `make check` | lint и test, то же, что проверяет CI |
| `make build` | собирает пакет в `dist/` |
| `make clean` | удаляет файлы сборки и кэши |

## Тесты

```bash
make test
```

Без make: `python3 -m pytest`.

## CI

GitHub Actions (`.github/workflows/ci.yml`) запускается на каждый pull request и push в `main`.
Шаги идут от дешёвых к дорогим, и если один упал, следующие не запускаются:

1. **Lint** - ruff.
2. **Tests** - pytest на Python 3.10 и 3.12.
3. **Build** - сборка wheel и sdist, контрольные суммы SHA-256, пакет сохраняется как артефакт.
4. **Migrations** - собранный пакет (а не код из репозитория) ставится в чистое окружение, все
   миграции применяются к пустой базе, повторный запуск проверяет, что больше ничего не меняется.
