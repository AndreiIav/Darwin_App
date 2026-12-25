import sqlite3
from contextlib import closing
from unittest.mock import Mock

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

import application
from application import db, init_app, run_warm_up_queries
from application.cli_database.cli_data_repository import (
    create_database,
    create_fts_table,
)


def test_run_warm_up_queries_uses_configured_database(warm_up_app, caplog):
    legacy_path = warm_up_app.config["DATABASE_FOLDER"] / "app.db"
    create_database(legacy_path)
    create_fts_table(legacy_path)
    original_legacy_content = legacy_path.read_bytes()
    statements = []
    released_connections = []
    with warm_up_app.app_context():
        engine = db.engine
    event.listen(
        engine,
        "before_cursor_execute",
        lambda conn, cursor, statement, parameters, context, executemany: (
            statements.append(statement)
        ),
    )
    event.listen(
        engine,
        "checkin",
        lambda connection, record: released_connections.append(connection),
    )

    run_warm_up_queries(warm_up_app)

    assert len(statements) == 2
    assert "SELECT m.id, m.name, my.id" in statements[0]
    assert "SELECT mnc.id, mnc.magazine_number_id" in statements[1]
    assert "warm_up query 1 executed: 2 rows returned" in caplog.text
    assert "warm_up query 2 executed: 3 rows returned" in caplog.text
    assert len(released_connections) == 1
    assert released_connections[0] is not None
    assert legacy_path.read_bytes() == original_legacy_content


def test_run_warm_up_queries_does_not_create_legacy_database(warm_up_app):
    legacy_path = warm_up_app.config["DATABASE_FOLDER"] / "app.db"

    run_warm_up_queries(warm_up_app)

    assert not legacy_path.exists()


@pytest.mark.parametrize("failure_stage", ["connect", "first-query", "second-query"])
def test_run_warm_up_queries_logs_errors_and_releases_connection(
    warm_up_app, monkeypatch, caplog, failure_stage
):
    with warm_up_app.app_context():
        engine = db.engine
    released_connections = []
    event.listen(
        engine,
        "checkin",
        lambda connection, record: released_connections.append(connection),
    )
    if failure_stage == "connect":
        monkeypatch.setattr(
            engine, "connect", Mock(side_effect=SQLAlchemyError("Connection failed"))
        )
    else:
        table = (
            "magazines"
            if failure_stage == "first-query"
            else "magazine_number_content_fts"
        )
        with closing(sqlite3.connect(engine.url.database)) as conn:
            with conn:
                conn.execute(f"DROP TABLE {table}")

    run_warm_up_queries(warm_up_app)

    assert "warm_up queries failed" in caplog.text
    assert "warm_up total duration:" in caplog.text
    assert "warm_up query 2 executed" not in caplog.text
    assert ("warm_up query 1 executed" in caplog.text) == (
        failure_stage == "second-query"
    )
    assert len(released_connections) == (0 if failure_stage == "connect" else 1)


def test_run_warm_up_queries_logs_query_and_total_durations(
    warm_up_app, monkeypatch, caplog
):
    monkeypatch.setattr(
        application,
        "perf_counter",
        Mock(side_effect=[10.0, 11.0, 12.25, 13.0, 15.5, 16.0]),
    )

    run_warm_up_queries(warm_up_app)

    messages = [record.getMessage() for record in caplog.records]
    assert messages == [
        "warm_up query 1 executed: 2 rows returned in 1.250 seconds",
        "warm_up query 2 executed: 3 rows returned in 2.500 seconds",
        "warm_up total duration: 6.000 seconds",
    ]


@pytest.mark.parametrize(
    "config_type, should_warm_up",
    [
        ("config.DevelopmentConfig", True),
        ("config.ProductionConfig", True),
        ("config.TestingConfig", False),
        ("config.DemoConfig", False),
    ],
)
def test_init_app_preserves_warm_up_policy(monkeypatch, config_type, should_warm_up):
    warm_up = Mock()
    monkeypatch.setattr(application, "run_warm_up_queries", warm_up)
    monkeypatch.setattr(application, "configure_logging", lambda app: None)
    monkeypatch.setattr("config.ProductionConfig.CACHE_TYPE", "SimpleCache")
    monkeypatch.setenv("CONFIG_TYPE", config_type)

    app = init_app()

    if should_warm_up:
        warm_up.assert_called_once_with(app)
    else:
        warm_up.assert_not_called()


@pytest.mark.parametrize(
    "config_type", ["config.DevelopmentConfig", "config.ProductionConfig"]
)
def test_init_app_continues_after_warm_up_database_error(
    warm_up_app, monkeypatch, caplog, config_type
):
    monkeypatch.setenv("CONFIG_TYPE", config_type)
    monkeypatch.setattr(
        f"{config_type}.SQLALCHEMY_DATABASE_URI",
        warm_up_app.config["SQLALCHEMY_DATABASE_URI"],
    )
    monkeypatch.setattr(
        f"{config_type}.DATABASE_FOLDER", warm_up_app.config["DATABASE_FOLDER"]
    )
    monkeypatch.setattr("config.ProductionConfig.CACHE_TYPE", "SimpleCache")
    monkeypatch.setattr(application, "configure_logging", lambda app: None)
    with warm_up_app.app_context():
        database_path = db.engine.url.database
    with closing(sqlite3.connect(database_path)) as conn:
        with conn:
            conn.execute("DROP TABLE magazine_number_content_fts")

    app = init_app()
    try:
        assert "warm_up query 1 executed: 2 rows returned" in caplog.text
        assert "warm_up queries failed" in caplog.text
        assert "warm_up total duration:" in caplog.text
        assert "search_page_bp" in app.blueprints
    finally:
        with app.app_context():
            db.engine.dispose()
