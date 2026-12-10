# Основные команды проекта: make <цель>. Список целей: make help
PYTHON ?= python3

# Настройки из .env (если файл есть) передаются программе как переменные окружения
-include .env
export

.PHONY: help install run stats migrate migrate-status test lint check build clean

help:
	@echo "make install - поставить инструменты разработки из requirements-dev.txt"
	@echo "make run     - запустить игру"
	@echo "make stats   - показать статистику сыгранных партий"
	@echo "make migrate - применить новые миграции к базе (TICTACTOE_DB)"
	@echo "make migrate-status - какие миграции применены, а какие нет"
	@echo "make test    - запустить тесты"
	@echo "make lint    - проверить код линтером ruff"
	@echo "make check   - lint и test, то же, что проверяет CI"
	@echo "make build   - собрать пакет (wheel и sdist) в dist/"
	@echo "make clean   - удалить файлы сборки и кэши"

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

run:
	$(PYTHON) -m tictactoe

stats:
	$(PYTHON) -m tictactoe --stats

migrate:
	$(PYTHON) -m tictactoe.migrate

migrate-status:
	$(PYTHON) -m tictactoe.migrate --status

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

check: lint test

build:
	$(PYTHON) -m build

clean:
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache
