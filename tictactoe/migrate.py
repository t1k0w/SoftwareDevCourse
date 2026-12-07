"""Миграции базы данных.

Каждая миграция - это SQL-файл в папке tictactoe/migrations с именем вида
NNN_short_name.sql. Номер NNN задаёт порядок выполнения. Применённые
миграции записываются в таблицу schema_migrations, поэтому каждая
выполняется ровно один раз. На пустой базе выполняются все по порядку,
и получается схема, которая нужна этой версии программы.

Каждая миграция выполняется в отдельной транзакции вместе с записью в
schema_migrations: если в ней ошибка, база остаётся как была.

Запуск отдельно от игры:
    python3 -m tictactoe.migrate            применить новые миграции
    python3 -m tictactoe.migrate --status   показать, что применено
    python3 -m tictactoe.migrate --check    код 1, если есть неприменённые
"""

import argparse
import logging
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from .config import load_settings
from .logs import LOGGER_NAME, log_event, setup_logging
from .storage import connect, utc_now

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
FILE_NAME = re.compile(r"^(\d{3})_[a-z0-9_]+\.sql$")

log = logging.getLogger(LOGGER_NAME)


class MigrationError(Exception):
    pass


def find_migrations(folder=MIGRATIONS_DIR):
    """Список (версия, путь) в порядке номеров. Версия - имя файла без .sql."""
    by_number = {}
    for path in Path(folder).glob("*.sql"):
        match = FILE_NAME.match(path.name)
        if not match:
            raise MigrationError(f"имя файла не по шаблону NNN_name.sql: {path.name}")
        number = match.group(1)
        if number in by_number:
            raise MigrationError(
                f"две миграции с номером {number}: {by_number[number].name} и {path.name}"
            )
        by_number[number] = path
    return [(path.stem, path) for _, path in sorted(by_number.items())]


def applied_versions(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        " version TEXT PRIMARY KEY,"
        " applied_at TEXT NOT NULL)"
    )
    return {version for (version,) in conn.execute("SELECT version FROM schema_migrations")}


def pending(conn, folder=MIGRATIONS_DIR):
    applied = applied_versions(conn)
    return [version for version, _ in find_migrations(folder) if version not in applied]


def split_statements(sql):
    """Делит SQL-скрипт на отдельные команды.

    sqlite3.complete_statement понимает комментарии и строки в кавычках,
    поэтому точка с запятой внутри них команду не обрывает.
    """
    statements, current = [], ""
    for line in sql.splitlines(keepends=True):
        current += line
        if sqlite3.complete_statement(current):
            statements.append(current.strip())
            current = ""
    leftover = [line for line in current.splitlines()
                if line.strip() and not line.strip().startswith("--")]
    if leftover:
        raise MigrationError("в конце файла команда без ';'")
    return statements


def backup(conn, target):
    """Копия базы перед изменением схемы, чтобы было куда откатиться."""
    copy = sqlite3.connect(target)
    try:
        conn.backup(copy)
    finally:
        copy.close()


def backup_name(db_path):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{db_path}.bak-{stamp}"


def migrate(conn, folder=MIGRATIONS_DIR, backup_to=None):
    """Применяет все неприменённые миграции и возвращает их версии.

    Если в базе уже есть применённые миграции и есть что применять,
    а backup_to задан, сначала делается копия базы в файл backup_to.
    """
    applied = applied_versions(conn)
    known = find_migrations(folder)

    unknown = applied - {version for version, _ in known}
    if unknown:
        # База новее программы: например, программу откатили на прошлую
        # версию. Миграции совместимы назад, поэтому работаем дальше.
        log_event(log, logging.WARNING, "unknown_migrations", migrations=sorted(unknown))

    todo = [(version, path) for version, path in known if version not in applied]
    if todo and applied and backup_to:
        backup(conn, backup_to)
        log_event(log, logging.INFO, "database_backup", path=str(backup_to))

    done = []
    for version, path in todo:
        statements = split_statements(path.read_text(encoding="utf-8"))
        conn.execute("BEGIN")
        try:
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, utc_now()),
            )
        except sqlite3.Error as error:
            conn.execute("ROLLBACK")
            log_event(log, logging.ERROR, "migration_failed", migration=version,
                      error=str(error))
            raise MigrationError(f"миграция {version} не применилась: {error}") from error
        conn.execute("COMMIT")
        log_event(log, logging.INFO, "migration_applied", migration=version)
        done.append(version)
    return done


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python3 -m tictactoe.migrate",
        description="Применяет миграции к базе из TICTACTOE_DB.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="показать, какие миграции применены")
    group.add_argument("--check", action="store_true",
                       help="ничего не менять, выйти с кодом 1, если есть неприменённые миграции")
    args = parser.parse_args(argv)

    settings = load_settings()
    setup_logging(settings)
    conn = connect(settings.db_path)
    try:
        if args.status:
            applied = applied_versions(conn)
            for version, _ in find_migrations():
                print(f"[{'x' if version in applied else ' '}] {version}")
            return 0
        if args.check:
            waiting = pending(conn)
            for version in waiting:
                print(f"не применена: {version}")
            return 1 if waiting else 0
        done = migrate(conn, backup_to=backup_name(settings.db_path))
    except MigrationError as error:
        print(f"Ошибка миграции: {error}", file=sys.stderr)
        return 1
    finally:
        conn.close()

    if done:
        print(f"База {settings.db_path}: применены миграции {', '.join(done)}")
    else:
        print(f"База {settings.db_path}: новых миграций нет")
    return 0


if __name__ == "__main__":
    sys.exit(main())
