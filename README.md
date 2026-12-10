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
