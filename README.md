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
{"ts": "2026-12-07T18:41:18.417Z", "level": "info", "service": "tictactoe", "version": "0.2.0", "event": "game_finished", "game_id": "4f0c1a9b2d3e", "winner": "X", "moves": 7, "duration_ms": 18250}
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

## Установка

```bash
pip install .
tictactoe
```

## Команды make

| Команда | Что делает |
|---|---|
| `make run` | запускает игру |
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
