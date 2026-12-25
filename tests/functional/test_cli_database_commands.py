import csv
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from application.cli_database import cli_data_repository

# -------------------------------
# create_new_database command tests
# -------------------------------


@pytest.mark.parametrize("database_name", ["test", "demo"])
def test_cli_create_database_correct_tables_and_data(
    test_cli_app, database_name, monkeypatch, tmp_path
):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_folder = test_cli_app.config["DATABASE_FOLDER"]

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create", database_name])
    assert res.exit_code == 0

    path_database = database_folder / f"{database_name}.db"
    conn = sqlite3.connect(path_database)
    c = conn.cursor()

    magazines_inserted_data = c.execute("SELECT * FROM magazines").fetchall()
    magazine_year_inserted_data = c.execute("SELECT * FROM magazine_year").fetchall()
    magazine_number_inserted_data = c.execute(
        "SELECT * FROM magazine_number"
    ).fetchall()
    magazine_number_content_inserted_data = c.execute(
        "SELECT * FROM magazine_number_content"
    ).fetchall()
    magazine_details_inserted_data = c.execute(
        "SELECT * FROM magazine_details"
    ).fetchall()
    fts_table_inserted_data = c.execute(
        """
        SELECT *
        FROM magazine_number_content mnc
        INNER JOIN magazine_number_content_fts mncf ON mnc.id = mncf.rowid
        WHERE magazine_number_content_fts MATCH '"magazine_content"*'
        """
    ).fetchall()
    conn.close()

    assert magazines_inserted_data == [
        (1, "magazine_name_1", "magazine_link_1"),
        (2, "magazine_name_2", "magazine_link_2"),
    ]
    assert magazine_year_inserted_data == [
        (1, 1, "year_1", "year_link_1"),
        (2, 1, "year_2", "year_link_2"),
    ]
    assert magazine_number_inserted_data == [
        (1, 1, "number_1", "number_link_1"),
        (2, 1, "number_2", "number_link_2"),
    ]
    assert magazine_number_content_inserted_data == [
        (1, 1, "magazine_content_1", 1),
        (2, 1, "magazine_content_2", 2),
    ]
    assert magazine_details_inserted_data == [(1, 1, "year_1", 1, 2)]
    assert len(fts_table_inserted_data) == 2
    assert set(tmp_path.iterdir()) == {path_database}


@pytest.mark.parametrize("database_name", ["test", "demo"])
def test_cli_create_database_correct_confirmation_message(
    test_cli_app, database_name, monkeypatch, tmp_path
):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_folder = test_cli_app.config["DATABASE_FOLDER"]

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create", database_name])

    standard_output = res.stdout

    assert res.exit_code == 0
    assert f"database {database_name} created in {database_folder}" in standard_output


def test_cli_create_database_with_incorrect_database_name_argument(test_cli_app):
    database_name = "wrong_name"

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create", database_name])

    assert res.exit_code == 2
    assert f"Error: Invalid value: {database_name}" in res.output


def test_cli_create_database_with_already_existing_database_file(
    test_cli_app, monkeypatch, tmp_path
):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_folder = test_cli_app.config["DATABASE_FOLDER"]
    database_name = "test"
    database_path = database_folder / f"{database_name}.db"

    # create a sqlite3 .db file
    conn = sqlite3.connect(database_path)
    conn.close()
    original_content = database_path.read_bytes()

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create", database_name])

    assert res.exit_code == 2
    assert f"{database_name} database already exists." in res.output
    assert database_path.read_bytes() == original_content
    assert set(tmp_path.iterdir()) == {database_path}


def test_cli_create_database_with_missing_database_name_argument(test_cli_app):
    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create"])

    assert res.exit_code == 2
    assert "Error: Missing argument 'NAME'." in res.output


def test_cli_create_database_retries_after_missing_csv(
    test_cli_app, monkeypatch, tmp_path
):
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    files_to_tables = list(test_cli_app.config["FILES_TO_TABLES"])
    files_to_tables[-1] = ("missing_file.csv", "magazine_number_content")
    runner = test_cli_app.test_cli_runner()

    with monkeypatch.context() as patch:
        patch.setitem(test_cli_app.config, "FILES_TO_TABLES", files_to_tables)
        res = runner.invoke(args=["database", "create", "demo"])

    assert res.exit_code == 1
    assert "A required file or directory was not found" in res.output
    assert "missing_file.csv" in res.output
    assert "retry the command" in res.output
    assert "database demo created" not in res.output
    assert list(tmp_path.iterdir()) == []

    retry = runner.invoke(args=["database", "create", "demo"])
    assert retry.exit_code == 0
    assert set(tmp_path.iterdir()) == {tmp_path / "demo.db"}


def test_cli_create_database_retries_after_fts_failure(
    test_cli_app, monkeypatch, tmp_path
):
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    runner = test_cli_app.test_cli_runner()

    with monkeypatch.context() as patch:
        patch.setitem(test_cli_app.config, "ACCEPTED_FTS5_SPECIAL_CHARACTERS", "'")
        res = runner.invoke(args=["database", "create", "test"])

    assert res.exit_code == 1
    assert "Could not create test database" in res.output
    assert "tokenize" in res.output
    assert "retry the command" in res.output
    assert "database test created" not in res.output
    assert list(tmp_path.iterdir()) == []

    retry = runner.invoke(args=["database", "create", "test"])
    assert retry.exit_code == 0
    with closing(sqlite3.connect(tmp_path / "test.db")) as conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM magazine_number_content_fts "
            "WHERE magazine_number_content_fts MATCH '\"magazine_content\"*'"
        ).fetchone() == (2,)


@pytest.mark.parametrize(
    "invalid_content, expected_message",
    [
        pytest.param(b"1,1,missing_column\n", "bindings", id="row-width"),
        pytest.param(b"1,999,content,1\n", "FOREIGN KEY", id="foreign-key"),
        pytest.param(b"\xff", "decode", id="invalid-encoding"),
        pytest.param(
            b"1,1," + b"x" * (csv.field_size_limit() + 1) + b",1\n",
            "field larger than field limit",
            id="csv-reader-error",
        ),
    ],
)
def test_cli_create_database_retries_after_invalid_data(
    test_cli_app, monkeypatch, tmp_path, invalid_content, expected_message
):
    database_folder = tmp_path / "databases"
    database_folder.mkdir()
    files_path = tmp_path / "csv"
    files_path.mkdir()
    original_files_path = Path(test_cli_app.config["DATABASE_FILES"])
    for filename, table in test_cli_app.config["FILES_TO_TABLES"]:
        (files_path / filename).write_bytes(
            (original_files_path / filename).read_bytes()
        )
    source_file = files_path / "magazine_number_content_test_data.csv"
    original_content = source_file.read_bytes()
    source_file.write_bytes(invalid_content)
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", database_folder)
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FILES", files_path)
    runner = test_cli_app.test_cli_runner()

    res = runner.invoke(args=["database", "create", "demo"])

    assert res.exit_code == 1
    assert "Could not create demo database" in res.output
    assert expected_message in res.output
    assert "retry the command" in res.output
    assert "database demo created" not in res.output
    assert list(database_folder.iterdir()) == []

    source_file.write_bytes(original_content)
    retry = runner.invoke(args=["database", "create", "demo"])
    assert retry.exit_code == 0
    assert set(database_folder.iterdir()) == {database_folder / "demo.db"}


def test_cli_create_database_retries_after_filesystem_failure(
    test_cli_app, monkeypatch, tmp_path
):
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    runner = test_cli_app.test_cli_runner()

    def refuse_publication(source, destination):
        raise PermissionError("publication denied")

    with monkeypatch.context() as patch:
        patch.setattr(cli_data_repository.os, "link", refuse_publication)
        res = runner.invoke(args=["database", "create", "demo"])

    assert res.exit_code == 1
    assert "Could not create demo database" in res.output
    assert "publication denied" in res.output
    assert "retry the command" in res.output
    assert list(tmp_path.iterdir()) == []

    retry = runner.invoke(args=["database", "create", "demo"])
    assert retry.exit_code == 0
    assert set(tmp_path.iterdir()) == {tmp_path / "demo.db"}


def test_cli_create_database_preserves_competing_destination(
    test_cli_app, monkeypatch, tmp_path
):
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    original_link = cli_data_repository.os.link

    def publish_competing_database(source, destination):
        Path(destination).write_bytes(b"competing database")
        original_link(source, destination)

    monkeypatch.setattr(cli_data_repository.os, "link", publish_competing_database)
    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "create", "test"])

    assert res.exit_code == 2
    assert "test database already exists." in res.output
    assert (tmp_path / "test.db").read_bytes() == b"competing database"
    assert set(tmp_path.iterdir()) == {tmp_path / "test.db"}


def test_cli_create_database_reports_unsupported_table(
    test_cli_app, monkeypatch, tmp_path
):
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    files_to_tables = [("magazines_test_data.csv", "unsupported_table")]
    monkeypatch.setitem(test_cli_app.config, "FILES_TO_TABLES", files_to_tables)
    runner = test_cli_app.test_cli_runner()

    res = runner.invoke(args=["database", "create", "test"])

    assert res.exit_code == 1
    assert "Could not create test database" in res.output
    assert "Unsupported database table 'unsupported_table'" in res.output
    assert list(tmp_path.iterdir()) == []


def test_cli_create_database_retries_after_missing_destination_directory(
    test_cli_app, monkeypatch, tmp_path
):
    database_folder = tmp_path / "missing_directory"
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", database_folder)
    runner = test_cli_app.test_cli_runner()

    res = runner.invoke(args=["database", "create", "test"])

    assert res.exit_code == 1
    assert "A required file or directory was not found" in res.output
    assert "missing_directory" in res.output
    assert "retry the command" in res.output
    assert not database_folder.exists()

    database_folder.mkdir()
    retry = runner.invoke(args=["database", "create", "test"])
    assert retry.exit_code == 0
    assert set(database_folder.iterdir()) == {database_folder / "test.db"}


# --------------------------------
# remove_database_file command tests
# --------------------------------


def test_cli_remove_database_file_deletes_database(test_cli_app, monkeypatch, tmp_path):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_folder = test_cli_app.config["DATABASE_FOLDER"]
    database_name = "test"
    database_path = database_folder / f"{database_name}.db"

    # create a sqlite3 .db file
    conn = sqlite3.connect(database_path)
    conn.close()

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "remove", database_name])

    assert f"{database_name} database was removed from {database_folder}" in res.output


def test_cli_remove_database_file_to_be_removed_does_not_exist(
    test_cli_app, monkeypatch, tmp_path
):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_name = "test"

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "remove", database_name])

    assert res.exit_code == 2
    assert f"{database_name} database does not exist." in res.output


def test_cli_remove_database_file_with_incorrect_database_name(
    test_cli_app, monkeypatch, tmp_path
):
    # Set the DATABASE_FOLDER to use tmp_path
    monkeypatch.setitem(test_cli_app.config, "DATABASE_FOLDER", tmp_path)
    database_name = "wrong_name"

    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "remove", database_name])

    assert res.exit_code == 2
    assert f"Error: Invalid value: {database_name}" in res.output


def test_cli_remove_database_with_missing_database_name_argument(test_cli_app):
    runner = test_cli_app.test_cli_runner()
    res = runner.invoke(args=["database", "remove"])

    assert res.exit_code == 2
    assert "Error: Missing argument 'NAME'." in res.output
