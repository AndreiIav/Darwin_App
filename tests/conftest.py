import logging
import os
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

import pytest
from flask import Flask

from application import cache, db, init_app
from application.cli_database.cli_data_repository import (
    create_database,
    create_fts_table,
)
from application.search_page import search_page_routes
from application.search_page.helpers import store_s_word_in_session
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    paginate_results,
)


@pytest.fixture(scope="module")
def test_client():
    # Set the Testing configuration prior to creating the Flask application
    os.environ["CONFIG_TYPE"] = "config.TestingConfig"
    app = init_app()

    # Create a test client using the Flask application configured for testing
    with app.test_client() as testing_client:
        # Establish an application context
        with app.app_context():
            yield testing_client


@pytest.fixture(scope="module")
def test_cli_app():
    # Set the Testing configuration prior to creating the Flask application
    os.environ["CONFIG_TYPE"] = "config.TestingConfig"

    app = init_app()

    yield app


@pytest.fixture
def warm_up_app(tmp_path):
    """Provide an isolated app with a small SQLite/FTS corpus for warm-up tests."""
    database_path = tmp_path / "configured.db"
    create_database(database_path)
    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("INSERT INTO magazines VALUES (1, 'Magazine', 'link')")
            conn.execute("INSERT INTO magazine_year VALUES (1, 1, '1930', 'link')")
            conn.executemany(
                "INSERT INTO magazine_number VALUES (?, 1, ?, 'link')",
                [(1, "1"), (2, "2")],
            )
            conn.executemany(
                "INSERT INTO magazine_number_content VALUES (?, ?, 'bucuresti', ?)",
                [(1, 1, 1), (2, 1, 2), (3, 2, 1)],
            )
    create_fts_table(database_path)

    legacy_folder = tmp_path / "legacy"
    legacy_folder.mkdir()
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{database_path.as_posix()}",
        DATABASE_FOLDER=legacy_folder,
    )
    db.init_app(app)
    app.logger.setLevel(logging.INFO)
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def search_client(test_client):
    """Provide a fresh search client and clear cached results around each test."""
    cache.clear()
    try:
        with test_client.application.test_client() as client:
            yield client
    finally:
        cache.clear()


@pytest.fixture
def no_search_work(monkeypatch):
    """Fail if invalid input reaches session storage or search operations."""

    def unexpected_call(*args, **kwargs):
        pytest.fail("Invalid input must return before session storage or search work")

    for name in (
        "store_s_word_in_session",
        "get_details_for_searched_term",
        "get_details_for_searched_term_for_specific_magazine",
        "get_distinct_magazine_names_and_count_for_searched_term",
        "paginate_results",
        "get_previews_for_page_id",
    ):
        monkeypatch.setattr(search_page_routes, name, unexpected_call)
    for name in ("has", "get", "add"):
        monkeypatch.setattr(cache, name, unexpected_call)


@pytest.fixture
def database_sources(tmp_path):
    """Copy the small CSV corpus into a disposable database-builder input folder."""
    files_path = tmp_path / "csv"
    files_path.mkdir()
    files_to_tables = [
        ("magazines_test_data.csv", "magazines"),
        ("magazine_year_test_data.csv", "magazine_year"),
        ("magazine_number_test_data.csv", "magazine_number"),
        ("magazine_number_content_test_data.csv", "magazine_number_content"),
    ]
    test_data_path = Path(__file__).resolve().parent / "test_data"
    for filename, table in files_to_tables:
        (files_path / filename).write_bytes((test_data_path / filename).read_bytes())
    return files_path, files_to_tables


@pytest.fixture
def failed_cleanup(monkeypatch):
    """Simulate cleanup failure, then remove the retained temporary directories."""
    original_cleanup = tempfile.TemporaryDirectory.cleanup
    directories = []

    def refuse_cleanup(directory):
        directories.append(directory)
        raise PermissionError("cleanup denied")

    monkeypatch.setattr(tempfile.TemporaryDirectory, "cleanup", refuse_cleanup)
    yield directories
    for directory in directories:
        original_cleanup(directory)


@pytest.fixture(scope="module")
def start_app_server():
    # Specify the port for the Flask app to run on
    port = os.environ.get("FLASK_RUN_PORT", 5001)  # Default to 5001 if not set

    # Set the Testing configuration prior to starting the app server
    os.environ["CONFIG_TYPE"] = "config.TestingConfig"

    # Start the Flask app in a subprocess with the specified port
    process = subprocess.Popen(["flask", "run", "--port", str(port)])
    # Wait a few seconds for the server to start
    time.sleep(1)

    server_address = f"http://localhost:{port}"

    yield server_address

    # Terminate the Flask app after tests are done
    process.terminate()
    process.wait()


@pytest.fixture
def s_word_in_session():
    # Set the Testing configuration prior to creating the Flask application
    os.environ["CONFIG_TYPE"] = "config.TestingConfig"
    app = init_app()

    with app.test_request_context(
        "/results/search", query_string={"search_box": "fotbal"}
    ):
        yield store_s_word_in_session


@pytest.fixture(scope="class")
def set_up_data_for_previews_for_page_id():
    s_word = "andrei mocioni"
    formatted_s_word = "andrei+mocioni"
    details_searched_term = get_details_for_searched_term(formatted_s_word)
    # get only one result by setting per_page = 1
    paginated_details_for_searched_term = paginate_results(
        details_searched_term, page=1, per_page=1, error_out=False
    )
    page_id = list(paginated_details_for_searched_term)[0][-1]

    return (s_word, page_id, paginated_details_for_searched_term)


@pytest.fixture
def create_test_db(tmp_path):
    path_db = tmp_path / "test.db"
    create_database(path_db)

    yield path_db


@pytest.fixture
def insert_data_in_magazines_table(create_test_db):
    database_path = create_test_db
    data = [
        (1, "magazine_name_1", "magazine_link_1"),
        (2, "magazine_name_2", "magazine_link_2"),
    ]

    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = 1")  # to enable foreign keys
            c = conn.cursor()

            c.executemany(
                "INSERT INTO magazines(id,name,magazine_link) VALUES(?,?,?)",
                data,
            )

    yield database_path


@pytest.fixture
def insert_data_in_magazine_year_table(insert_data_in_magazines_table):
    database_path = insert_data_in_magazines_table
    data = [
        (1, 1, "year_1", "year_link_1"),
        (2, 1, "year_2", "year_link_2"),
    ]

    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = 1")  # to enable foreign keys
            c = conn.cursor()

            c.executemany(
                "INSERT INTO magazine_year(id,magazine_id,year,magazine_year_link) VALUES (?,?,?,?)",
                data,
            )

    yield database_path


@pytest.fixture
def insert_data_in_magazine_number_table(insert_data_in_magazine_year_table):
    database_path = insert_data_in_magazine_year_table
    data = [
        (1, 1, "number_1", "number_link_1"),
        (2, 1, "number_2", "number_link_2"),
    ]

    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = 1")  # to enable foreign keys
            c = conn.cursor()

            c.executemany(
                "INSERT INTO magazine_number(id,magazine_year_id,magazine_number,magazine_number_link) VALUES (?,?,?,?)",
                data,
            )

    yield database_path


@pytest.fixture
def insert_data_in_magazine_number_content_table(insert_data_in_magazine_number_table):
    database_path = insert_data_in_magazine_number_table
    data = [
        (1, 1, "magazine_content_1", 1),
        (2, 1, "magazine_content_2", 2),
    ]

    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = 1")  # to enable foreign keys
            c = conn.cursor()

            c.executemany(
                "INSERT INTO magazine_number_content(id,magazine_number_id,magazine_content,magazine_page) VALUES(?,?,?,?)",
                data,
            )

    yield database_path
