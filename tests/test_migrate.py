import json
import sqlite3

import pytest

from tictactoe import __version__
from tictactoe import migrate as m
from tictactoe.config import Settings
from tictactoe.logs import setup_logging
from tictactoe.storage import connect


@pytest.fixture
def conn(tmp_path):
    connection = connect(str(tmp_path / "test.db"))
    yield connection
    connection.close()


def write(folder, name, sql):
    (folder / name).write_text(sql, encoding="utf-8")


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "migrations"
    path.mkdir()
    write(path, "001_create_t.sql", "-- таблица; с точкой с запятой в комментарии\n"
                                    "CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT);\n")
    write(path, "002_add_note.sql", "ALTER TABLE t ADD COLUMN note TEXT;\n"
                                    "INSERT INTO t (name, note) VALUES ('a;b', 'x');\n")
    return path


def columns(conn, table):
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def test_empty_database_gets_all_migrations_in_order(conn, folder):
    assert m.migrate(conn, folder) == ["001_create_t", "002_add_note"]
    assert columns(conn, "t") == ["id", "name", "note"]
    assert m.applied_versions(conn) == {"001_create_t", "002_add_note"}
    assert conn.execute("SELECT name FROM t").fetchone() == ("a;b",)


def test_second_run_applies_nothing(conn, folder):
    m.migrate(conn, folder)
    assert m.migrate(conn, folder) == []
    assert m.pending(conn, folder) == []


def test_only_new_migrations_are_applied(conn, folder):
    (folder / "002_add_note.sql").rename(folder.parent / "later.sql")
    assert m.migrate(conn, folder) == ["001_create_t"]
    (folder.parent / "later.sql").rename(folder / "002_add_note.sql")
    assert m.pending(conn, folder) == ["002_add_note"]
    assert m.migrate(conn, folder) == ["002_add_note"]


def test_broken_migration_is_rolled_back(conn, folder):
    m.migrate(conn, folder)
    # первая команда выполнится, вторая упадёт: должна откатиться вся миграция
    write(folder, "003_broken.sql", "ALTER TABLE t ADD COLUMN extra TEXT;\n"
                                    "INSERT INTO missing_table VALUES (1);\n")
    with pytest.raises(m.MigrationError, match="003_broken"):
        m.migrate(conn, folder)
    assert "extra" not in columns(conn, "t")
    assert "003_broken" not in m.applied_versions(conn)
    assert not conn.in_transaction


def test_order_follows_numbers_not_creation(folder):
    write(folder, "010_late.sql", "SELECT 1;\n")
    write(folder, "003_middle.sql", "SELECT 1;\n")
    versions = [version for version, _ in m.find_migrations(folder)]
    assert versions == ["001_create_t", "002_add_note", "003_middle", "010_late"]


@pytest.mark.parametrize("name", ["1_short.sql", "004-dash.sql", "005_Upper.sql"])
def test_bad_file_name(folder, name):
    write(folder, name, "SELECT 1;\n")
    with pytest.raises(m.MigrationError, match="NNN_name"):
        m.find_migrations(folder)


def test_duplicate_number(folder):
    write(folder, "002_other.sql", "SELECT 1;\n")
    with pytest.raises(m.MigrationError, match="002"):
        m.find_migrations(folder)


def test_statement_without_semicolon(folder):
    write(folder, "003_no_end.sql", "SELECT 1\n")
    with pytest.raises(m.MigrationError, match="';'"):
        m.split_statements((folder / "003_no_end.sql").read_text())


def test_backup_before_changing_existing_database(conn, folder, tmp_path):
    (folder / "002_add_note.sql").rename(tmp_path / "later.sql")
    m.migrate(conn, folder)
    (tmp_path / "later.sql").rename(folder / "002_add_note.sql")

    copy = tmp_path / "before.db"
    m.migrate(conn, folder, backup_to=str(copy))
    # в копии схема до миграции 002
    saved = sqlite3.connect(copy)
    assert columns(saved, "t") == ["id", "name"]
    saved.close()


def test_no_backup_for_new_database(conn, folder, tmp_path):
    m.migrate(conn, folder, backup_to=str(tmp_path / "before.db"))
    assert not (tmp_path / "before.db").exists()


def test_unknown_applied_migration_is_tolerated(conn, folder):
    m.migrate(conn, folder)
    (folder / "002_add_note.sql").unlink()
    # база новее программы: ничего не делаем, но и не падаем
    assert m.migrate(conn, folder) == []


def test_log_keeps_program_version(conn, folder, tmp_path):
    path = tmp_path / "migrate.log"
    logger = setup_logging(Settings(log_file=str(path)))
    m.migrate(conn, folder)
    for handler in logger.handlers:
        handler.close()
    logger.handlers = []
    applied = [json.loads(line) for line in path.read_text().splitlines()]
    assert [e["migration"] for e in applied] == ["001_create_t", "002_add_note"]
    assert all(e["version"] == __version__ for e in applied)
