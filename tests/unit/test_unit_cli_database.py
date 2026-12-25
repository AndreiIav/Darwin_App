import os
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import pytest
from flask import current_app

from application.cli_database import cli_data_repository
from application.cli_database.cli_data_repository import (
    create_database,
    create_fts_table,
    create_magazine_details_table,
    get_data_from_csv_file,
    write_data_to_database,
    write_to_database,
)


class TestCreateDatabase:
    def test_create_database_file_is_created(self, tmp_path):
        path_database = tmp_path / "test.db"

        create_database(path_database)

        assert path_database.is_file()

    def test_create_database_creates_correct_tables(self, tmp_path):
        path_database = tmp_path / "test.db"
        tables_to_be_created = [
            "magazines",
            "magazine_year",
            "magazine_number",
            "magazine_number_content",
        ]

        create_database(path_database)
        conn = sqlite3.connect(path_database)
        c = conn.cursor()
        tables = c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()

        existing_tables = [t[0] for t in tables]

        for table in tables_to_be_created:
            assert table in existing_tables


class TestGetDataFromCsv:
    def test_get_data_from_csv_reads_data_correctly(self, test_client):
        files_path = Path(current_app.config["DATABASE_FILES"])
        file_path = files_path / "get_data_from_csv_test_data.csv"

        res = get_data_from_csv_file(file_path)

        assert res == [
            ("test_data_1", "test_data_2", "test_data_3", "test_data_4"),
            ("test_data_5", "test_data_6", "test_data_7", "test_data_8"),
        ]


class TestWriteToDatabase:
    def test_write_to_database_in_magazines_table(self, create_test_db):
        path_database = create_test_db
        test_data = [
            (1, "magazine_name_1", "magazine_link_1"),
            (2, "magazine_name_2", "magazine_link_2"),
        ]

        write_to_database(path_database, "magazines", test_data)

        conn = sqlite3.connect(path_database)
        c = conn.cursor()
        inserted_data = c.execute("SELECT * FROM magazines").fetchall()
        conn.close()

        for row in range(len(test_data)):
            for column in range(len(test_data[row])):
                assert test_data[row][column] == inserted_data[row][column]

    def test_write_to_database_in_magazine_year_table(
        self, create_test_db, insert_data_in_magazines_table
    ):
        path_database = create_test_db
        test_data = [
            (1, 1, "year_1", "year_link_1"),
            (2, 1, "year_2", "year_link_2"),
        ]

        write_to_database(path_database, "magazine_year", test_data)

        conn = sqlite3.connect(path_database)
        c = conn.cursor()
        inserted_data = c.execute("SELECT * FROM magazine_year").fetchall()
        conn.close()

        for row in range(len(test_data)):
            for column in range(len(test_data[row])):
                assert test_data[row][column] == inserted_data[row][column]

    def test_write_to_database_in_magazine_number_table(
        self, create_test_db, insert_data_in_magazine_year_table
    ):
        path_database = create_test_db
        test_data = [
            (1, 1, "number_1", "number_link_1"),
            (2, 1, "number_2", "number_link_2"),
        ]

        write_to_database(path_database, "magazine_number", test_data)

        conn = sqlite3.connect(path_database)
        c = conn.cursor()
        inserted_data = c.execute("SELECT * FROM magazine_number").fetchall()
        conn.close()

        for row in range(len(test_data)):
            for column in range(len(test_data[row])):
                assert test_data[row][column] == inserted_data[row][column]

    def test_write_to_database_in_magazine_magazine_number_content_table(
        self, create_test_db, insert_data_in_magazine_number_table
    ):
        path_database = create_test_db
        test_data = [
            (1, 1, "magazine_content_1", 1),
            (2, 1, "magazine_content_2", 2),
        ]

        write_to_database(path_database, "magazine_number_content", test_data)

        conn = sqlite3.connect(path_database)
        c = conn.cursor()
        inserted_data = c.execute("SELECT * FROM magazine_number_content").fetchall()
        conn.close()

        for row in range(len(test_data)):
            for column in range(len(test_data[row])):
                assert test_data[row][column] == inserted_data[row][column]

    def test_write_to_database_rolls_back_batch_with_invalid_foreign_key(
        self, insert_data_in_magazines_table
    ):
        database_path = insert_data_in_magazines_table
        data = [
            (1, 1, "valid_year", "valid_link"),
            (2, 999, "invalid_year", "invalid_link"),
        ]

        with pytest.raises(
            sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"
        ):
            write_to_database(database_path, "magazine_year", data)

        with closing(sqlite3.connect(database_path)) as conn:
            assert conn.execute("SELECT * FROM magazine_year").fetchall() == []


class TestWriteDataToDatabase:
    def test_write_data_to_database(self, test_client, create_test_db):
        files_path = Path(current_app.config["DATABASE_FILES"])
        database_path = create_test_db
        files_to_tables = current_app.config["FILES_TO_TABLES"]

        write_data_to_database(files_path, database_path, files_to_tables)

        conn = sqlite3.connect(database_path)
        c = conn.cursor()
        magazines_inserted_data = c.execute("SELECT * FROM magazines").fetchall()
        magazine_year_inserted_data = c.execute(
            "SELECT * FROM magazine_year"
        ).fetchall()
        magazine_number_inserted_data = c.execute(
            "SELECT * FROM magazine_number"
        ).fetchall()
        magazine_number_content_data = c.execute(
            "SELECT * FROM magazine_number_content"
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
        assert magazine_number_content_data == [
            (1, 1, "magazine_content_1", 1),
            (2, 1, "magazine_content_2", 2),
        ]

    def test_write_data_to_database_with_missing_file_raises_error(
        self, test_client, create_test_db
    ):
        files_path = Path(current_app.config["DATABASE_FILES"])
        database_path = create_test_db
        missing_file = "fake_name"
        files_to_tables = [
            (f"{missing_file}", "magazines"),
        ]

        with pytest.raises(FileNotFoundError) as err:
            write_data_to_database(files_path, database_path, files_to_tables)

        assert "FileNotFoundError" and missing_file in str(err)


class TestCreateMagazineDetailsTable:
    def test_create_magazine_details_table_created(
        self, insert_data_in_magazine_number_content_table
    ):
        database_path = insert_data_in_magazine_number_content_table

        create_magazine_details_table(database_path)

        conn = sqlite3.connect(database_path)
        c = conn.cursor()
        inserted_data = c.execute("SELECT * FROM magazine_details").fetchall()
        conn.close()

        assert inserted_data == [(1, 1, "year_1", 1, 2)]


class TestCreateFtsTable:
    def test_create_fts_table_with_match_query(
        self, insert_data_in_magazine_number_content_table
    ):
        database_path = insert_data_in_magazine_number_content_table

        create_fts_table(database_path)

        conn = sqlite3.connect(database_path)
        c = conn.cursor()
        inserted_data = c.execute(
            """
        SELECT *
        FROM magazine_number_content mnc
        INNER JOIN magazine_number_content_fts mncf ON mnc.id = mncf.rowid
        WHERE magazine_number_content_fts MATCH '"magazine_content"*'
           """
        ).fetchall()
        conn.close()

        assert len(inserted_data) == 2


class TestDatabaseConnections:
    @pytest.mark.parametrize(
        "operation, filename, arguments",
        [
            pytest.param(create_database, "new.db", (), id="create-schema"),
            pytest.param(
                write_to_database,
                "test.db",
                ("magazines", [(3, "new_magazine", "new_link")]),
                id="insert-data",
            ),
            pytest.param(
                create_magazine_details_table, "test.db", (), id="create-summary"
            ),
            pytest.param(create_fts_table, "test.db", (), id="create-fts"),
        ],
    )
    def test_connection_is_closed_after_success(
        self,
        insert_data_in_magazine_number_content_table,
        monkeypatch,
        operation,
        filename,
        arguments,
    ):
        database_path = insert_data_in_magazine_number_content_table.parent / filename
        with closing(sqlite3.connect(database_path)) as connection:

            def connect_database(database_path):
                return connection

            monkeypatch.setattr(
                "application.cli_database.cli_data_repository.sqlite3.connect",
                connect_database,
            )

            operation(database_path, *arguments)

            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                connection.execute("SELECT 1")

    @pytest.mark.parametrize(
        "operation, filename, arguments",
        [
            pytest.param(create_database, "test.db", (), id="existing-schema"),
            pytest.param(
                write_to_database,
                "test.db",
                ("magazine_year", [(3, 999, "invalid_year", "invalid_link")]),
                id="invalid-foreign-key",
            ),
            pytest.param(
                create_magazine_details_table, "empty.db", (), id="missing-tables"
            ),
            pytest.param(create_fts_table, "test.db", ("'",), id="invalid-tokenizer"),
        ],
    )
    def test_connection_is_closed_after_sql_error(
        self,
        insert_data_in_magazine_number_content_table,
        monkeypatch,
        operation,
        filename,
        arguments,
    ):
        database_path = insert_data_in_magazine_number_content_table.parent / filename
        with closing(sqlite3.connect(database_path)) as connection:

            def connect_database(database_path):
                return connection

            monkeypatch.setattr(
                "application.cli_database.cli_data_repository.sqlite3.connect",
                connect_database,
            )

            with pytest.raises(sqlite3.Error):
                operation(database_path, *arguments)

            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                connection.execute("SELECT 1")


class TestBuildDatabase:
    @pytest.fixture
    def database_sources(self, tmp_path):
        files_path = tmp_path / "csv"
        files_path.mkdir()
        files_to_tables = [
            ("magazines_test_data.csv", "magazines"),
            ("magazine_year_test_data.csv", "magazine_year"),
            ("magazine_number_test_data.csv", "magazine_number"),
            ("magazine_number_content_test_data.csv", "magazine_number_content"),
        ]
        test_data_path = Path(__file__).resolve().parents[1] / "test_data"
        for filename, table in files_to_tables:
            (files_path / filename).write_bytes(
                (test_data_path / filename).read_bytes()
            )
        return files_path, files_to_tables

    @pytest.fixture
    def failed_cleanup(self, monkeypatch):
        original_cleanup = tempfile.TemporaryDirectory.cleanup
        directories = []

        def refuse_cleanup(directory):
            directories.append(directory)
            raise PermissionError("cleanup denied")

        monkeypatch.setattr(tempfile.TemporaryDirectory, "cleanup", refuse_cleanup)
        yield directories
        for directory in directories:
            original_cleanup(directory)

    def test_build_database_publishes_complete_database(
        self, tmp_path, database_sources
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        cli_data_repository.build_database(
            database_path, files_path, files_to_tables, accepted_special_characters="_"
        )

        with closing(sqlite3.connect(database_path)) as conn:
            for filename, table in files_to_tables:
                assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (2,)
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            assert conn.execute("SELECT * FROM magazine_details").fetchall() == [
                (1, 1, "year_1", 1, 2)
            ]
            assert conn.execute(
                "SELECT id, magazine_page, typeof(magazine_page) "
                "FROM magazine_number_content ORDER BY id"
            ).fetchall() == [(1, 1, "integer"), (2, 2, "integer")]
            assert conn.execute(
                "SELECT rowid FROM magazine_number_content_fts "
                "WHERE magazine_number_content_fts MATCH '\"magazine_content\"*' "
                "ORDER BY rowid"
            ).fetchall() == [(1,), (2,)]
            # With '_' configured as a token character, 'content' is not a token.
            assert conn.execute(
                "SELECT COUNT(*) FROM magazine_number_content_fts "
                "WHERE magazine_number_content_fts MATCH 'content'"
            ).fetchone() == (0,)
        assert set(tmp_path.iterdir()) == {files_path, database_path}

    @pytest.mark.parametrize("existing_content", [b"", b"existing database"])
    def test_build_database_preserves_existing_destination(
        self, tmp_path, database_sources, existing_content
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        database_path.write_bytes(existing_content)

        with pytest.raises(FileExistsError):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert database_path.read_bytes() == existing_content
        assert set(tmp_path.iterdir()) == {files_path, database_path}

    def test_build_database_rejects_directory_destination(
        self, tmp_path, database_sources
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        database_path.mkdir()

        with pytest.raises(FileExistsError):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert database_path.is_dir()
        assert set(tmp_path.iterdir()) == {files_path, database_path}

    def test_build_database_retries_after_missing_csv(self, tmp_path, database_sources):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        source_file = files_path / "magazine_number_content_test_data.csv"
        original_content = source_file.read_bytes()
        source_file.unlink()

        with pytest.raises(FileNotFoundError):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert set(tmp_path.iterdir()) == {files_path}
        source_file.write_bytes(original_content)
        cli_data_repository.build_database(database_path, files_path, files_to_tables)
        assert database_path.is_file()

    @pytest.mark.parametrize(
        "invalid_content, expected_error",
        [
            pytest.param(
                "1,1,missing_column\n", sqlite3.ProgrammingError, id="row-width"
            ),
            pytest.param("1,999,content,1\n", sqlite3.IntegrityError, id="foreign-key"),
            pytest.param(
                "1,1,content,1\n1,1,duplicate,2\n",
                sqlite3.IntegrityError,
                id="duplicate-id",
            ),
        ],
    )
    def test_build_database_retries_after_invalid_data(
        self, tmp_path, database_sources, invalid_content, expected_error
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        source_file = files_path / "magazine_number_content_test_data.csv"
        original_content = source_file.read_bytes()
        source_file.write_text(invalid_content, encoding="utf-8")

        with pytest.raises(expected_error):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert set(tmp_path.iterdir()) == {files_path}
        source_file.write_bytes(original_content)
        cli_data_repository.build_database(database_path, files_path, files_to_tables)
        assert database_path.is_file()

    @pytest.mark.parametrize(
        "stage", ["create_magazine_details_table", "create_fts_table"]
    )
    def test_build_database_retries_after_late_failure(
        self, tmp_path, database_sources, monkeypatch, stage
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        def fail_stage(temporary_path, accepted_special_characters=""):
            assert temporary_path != database_path
            assert not database_path.exists()
            raise RuntimeError("build stage failed")

        with monkeypatch.context() as patch:
            patch.setattr(cli_data_repository, stage, fail_stage)
            with pytest.raises(RuntimeError, match="build stage failed"):
                cli_data_repository.build_database(
                    database_path, files_path, files_to_tables
                )

        assert set(tmp_path.iterdir()) == {files_path}
        cli_data_repository.build_database(database_path, files_path, files_to_tables)
        assert database_path.is_file()

    def test_build_database_retries_after_fts_error(self, tmp_path, database_sources):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        with pytest.raises(sqlite3.OperationalError):
            cli_data_repository.build_database(
                database_path,
                files_path,
                files_to_tables,
                accepted_special_characters="'",
            )

        assert set(tmp_path.iterdir()) == {files_path}
        cli_data_repository.build_database(database_path, files_path, files_to_tables)
        assert database_path.is_file()

    def test_build_database_retries_after_publication_error(
        self, tmp_path, database_sources, monkeypatch
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        def refuse_publication(source, destination):
            raise PermissionError("publication denied")

        with monkeypatch.context() as patch:
            patch.setattr(os, "link", refuse_publication)
            with pytest.raises(PermissionError, match="publication denied"):
                cli_data_repository.build_database(
                    database_path, files_path, files_to_tables
                )

        assert set(tmp_path.iterdir()) == {files_path}
        cli_data_repository.build_database(database_path, files_path, files_to_tables)
        assert database_path.is_file()

    def test_build_database_preserves_destination_created_during_build(
        self, tmp_path, database_sources, monkeypatch
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        original_link = os.link

        def publish_competing_database(source, destination):
            Path(destination).write_bytes(b"competing database")
            original_link(source, destination)

        monkeypatch.setattr(os, "link", publish_competing_database)
        with pytest.raises(FileExistsError):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert database_path.read_bytes() == b"competing database"
        assert set(tmp_path.iterdir()) == {files_path, database_path}

    def test_concurrent_builds_publish_one_complete_database(
        self, tmp_path, database_sources, monkeypatch
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        original_link = os.link
        publication_barrier = Barrier(2)

        def publish_together(source, destination):
            publication_barrier.wait(timeout=10)
            original_link(source, destination)

        def build_once():
            try:
                cli_data_repository.build_database(
                    database_path, files_path, files_to_tables
                )
            except FileExistsError:
                return "exists"
            return "created"

        monkeypatch.setattr(os, "link", publish_together)
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(build_once) for attempt in range(2)]
            assert sorted(future.result(timeout=10) for future in futures) == [
                "created",
                "exists",
            ]

        with closing(sqlite3.connect(database_path)) as conn:
            assert conn.execute(
                "SELECT COUNT(*) FROM magazine_number_content_fts "
                "WHERE magazine_number_content_fts MATCH 'magazine_content'"
            ).fetchone() == (2,)
        assert set(tmp_path.iterdir()) == {files_path, database_path}

    def test_build_database_cleans_up_after_interruption(
        self, tmp_path, database_sources, monkeypatch
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        def interrupt_build(temporary_path):
            raise KeyboardInterrupt

        monkeypatch.setattr(
            cli_data_repository, "create_magazine_details_table", interrupt_build
        )
        with pytest.raises(KeyboardInterrupt):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert set(tmp_path.iterdir()) == {files_path}

    def test_build_database_preserves_abandoned_temporary_files(
        self, tmp_path, database_sources
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        abandoned_directory = tmp_path / ".test.db-abandoned"
        abandoned_directory.mkdir()
        abandoned_database = abandoned_directory / "test.db"
        abandoned_database.write_bytes(b"previous attempt")

        cli_data_repository.build_database(database_path, files_path, files_to_tables)

        assert abandoned_database.read_bytes() == b"previous attempt"
        assert set(tmp_path.iterdir()) == {
            files_path,
            database_path,
            abandoned_directory,
        }

    def test_build_database_rejects_unsupported_table(self, tmp_path, database_sources):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"
        files_to_tables[0] = ("magazines_test_data.csv", "unsupported_table")

        with pytest.raises(ValueError, match="Unsupported database table"):
            cli_data_repository.build_database(
                database_path, files_path, files_to_tables
            )

        assert set(tmp_path.iterdir()) == {files_path}

    def test_cleanup_failure_preserves_original_build_error(
        self, tmp_path, database_sources, failed_cleanup, caplog
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        with pytest.raises(sqlite3.OperationalError):
            cli_data_repository.build_database(
                database_path,
                files_path,
                files_to_tables,
                accepted_special_characters="'",
            )

        assert not database_path.exists()
        assert "cleanup denied" in caplog.text
        assert failed_cleanup[0].name in caplog.text

    def test_cleanup_failure_reports_completed_build(
        self, tmp_path, database_sources, failed_cleanup, caplog
    ):
        files_path, files_to_tables = database_sources
        database_path = tmp_path / "test.db"

        cli_data_repository.build_database(database_path, files_path, files_to_tables)

        with closing(sqlite3.connect(database_path)) as conn:
            assert conn.execute("SELECT COUNT(*) FROM magazine_details").fetchone() == (
                1,
            )
        assert "cleanup denied" in caplog.text
        assert failed_cleanup[0].name in caplog.text
