import logging
import os
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from flask import Flask
from sqlalchemy import event

from application import (
    cache,
    csrf,
    db,
    init_app,
    register_blueprints,
    register_error_pages,
)
from application.cli_database.cli_data_repository import (
    create_database,
    create_fts_table,
)
from application.search_page import search_page_routes
from application.search_page.helpers import store_s_word_in_session
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    get_magazine_content_details_for_page_ids,
    paginate_results,
)

_SEARCH_FTS_SPECIAL_CHARACTERS = "-_.,„!?;:''"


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
def search_ordering_app(tmp_path):
    """Provide an active app context with a small corpus for search ordering."""
    database_path = tmp_path / "search_ordering.db"
    create_database(database_path)
    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = 1")
            conn.executemany(
                "INSERT INTO magazines VALUES (?, ?, 'link')",
                [(1, "Zulu"), (2, "Alpha")],
            )
            conn.executemany(
                "INSERT INTO magazine_year VALUES (?, ?, ?, 'link')",
                [(1, 1, "1931"), (2, 1, "1930"), (3, 2, "1929")],
            )
            conn.executemany(
                "INSERT INTO magazine_number VALUES (?, ?, ?, 'link')",
                [(1, 1, "2"), (2, 2, "2"), (3, 2, "10"), (4, 3, "1"), (5, 2, "10")],
            )
            # IDs conflict with metadata order, and two issues share sort keys.
            conn.executemany(
                "INSERT INTO magazine_number_content VALUES (?, ?, 'bucuresti', ?)",
                [
                    (90, 3, 2),
                    (10, 1, 1),
                    (70, 5, 2),
                    (30, 3, 10),
                    (50, 2, 1),
                    (60, 4, 1),
                    (80, 3, 2),
                    (20, 5, 2),
                    (40, 2, 2),
                ],
            )
            conn.execute(
                "INSERT INTO magazine_number_content VALUES (5, 3, 'unmatched', 1)"
            )
    create_fts_table(database_path, _SEARCH_FTS_SPECIAL_CHARACTERS)

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{database_path.as_posix()}"
    db.init_app(app)
    with app.app_context():
        try:
            yield app
        finally:
            db.session.remove()
            db.engine.dispose()


@pytest.fixture
def search_counts_client(search_ordering_app):
    """Provide search routes and an isolated cache over the small ordering corpus."""
    app = search_ordering_app
    app.template_folder = str(
        Path(__file__).resolve().parent.parent / "application" / "templates"
    )
    app.config.update(
        TESTING=True,
        SECRET_KEY="search-counts-test-key",
        WTF_CSRF_ENABLED=False,
        CACHE_TYPE="SimpleCache",
        CACHE_DEFAULT_TIMEOUT=300,
        ACCEPTED_FTS5_SPECIAL_CHARACTERS=_SEARCH_FTS_SPECIAL_CHARACTERS,
        PREVIEW_SUBSTRING_LENGTH=200,
        RESULTS_PER_PAGE=3,
        ERROR_OUT=True,
    )
    cache.init_app(app)
    csrf.init_app(app)
    register_blueprints(app)
    register_error_pages(app)
    cache.clear()
    try:
        with app.test_client() as client:
            yield client
    finally:
        cache.clear()


@pytest.fixture
def search_sql_statements(search_ordering_app):
    """Record SQL executed against the disposable search corpus."""
    statements = []
    engine = db.engine

    def record_statement(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record_statement)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", record_statement)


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

    for name in ("store_s_word_in_session", "get_search_results"):
        monkeypatch.setattr(search_page_routes, name, unexpected_call)
    for name in ("has", "get", "add", "set"):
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


@pytest.fixture
def browser_server_fakes(monkeypatch):
    """Control the server fixture's process, HTTP responses and clock in unit tests."""
    state = SimpleNamespace(now=0.0, sleeps=[], process=Mock())
    state.process.poll.return_value = None
    state.popen = Mock(return_value=state.process)
    state.response = MagicMock(status=200)
    state.response.__enter__.return_value = state.response
    state.connection = Mock()
    state.connection.getresponse.return_value = state.response
    state.http = Mock(return_value=state.connection)

    def advance(seconds):
        state.sleeps.append(seconds)
        state.now += seconds

    monkeypatch.delenv("FLASK_RUN_PORT", raising=False)
    monkeypatch.setenv("CONFIG_TYPE", "config.TestingConfig")
    monkeypatch.setattr(subprocess, "Popen", state.popen)
    monkeypatch.setattr(f"{__name__}.HTTPConnection", state.http)
    monkeypatch.setattr(f"{__name__}.monotonic", lambda: state.now)
    monkeypatch.setattr(f"{__name__}.sleep", advance)
    state.server = start_app_server.__wrapped__()
    try:
        yield state
    finally:
        state.server.close()


@pytest.fixture(scope="module")
def start_app_server():
    """Share a Flask server after its home page is ready, then clean it up."""
    port = int(os.environ.get("FLASK_RUN_PORT", 5001))
    os.environ["CONFIG_TYPE"] = "config.TestingConfig"
    process = subprocess.Popen(["flask", "run", "--port", str(port)])
    try:
        deadline = monotonic() + 30
        while True:
            return_code = process.poll()
            if return_code is not None:
                pytest.fail(
                    f"Flask exited before becoming ready; exit code {return_code}"
                )
            remaining = deadline - monotonic()
            if remaining <= 0:
                pytest.fail("Home page did not become ready within 30 seconds")
            try:
                with closing(
                    HTTPConnection("localhost", port, timeout=min(1, remaining))
                ) as connection:
                    connection.request("GET", "/")
                    with connection.getresponse() as response:
                        if response.status != 200:
                            pytest.fail(f"Home page returned HTTP {response.status}")
                if monotonic() < deadline:
                    break
            except OSError:
                pass
            remaining = deadline - monotonic()
            if remaining > 0:
                sleep(min(0.1, remaining))

        yield f"http://localhost:{port}"
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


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
def set_up_data_for_previews_for_page_id(test_client):
    """Provide ordered IDs and content for the existing corpus preview checks."""
    s_word = "andrei mocioni"
    formatted_s_word = "andrei+mocioni"
    details_searched_term = get_details_for_searched_term(formatted_s_word)
    # get only one result by setting per_page = 1
    paginated_details_for_searched_term = paginate_results(
        details_searched_term, page=1, per_page=1, error_out=False
    )
    page_ids = [result[-1] for result in paginated_details_for_searched_term]
    content_by_page_id = get_magazine_content_details_for_page_ids(page_ids)

    return s_word, page_ids, content_by_page_id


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
