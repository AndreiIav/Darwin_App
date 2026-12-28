from pathlib import Path
from unittest.mock import Mock

import pytest

import application
from application import cache, db, init_app
from application.cli_database.cli_data_repository import create_database
from application.home.home_data_repository import get_existent_magazines


def test_overrides_configure_database_cache_and_logging_before_initialization(
    monkeypatch, tmp_path
):
    database_path = tmp_path / "overridden.db"
    ignored_path = tmp_path / "unused-default.db"
    create_database(database_path)
    monkeypatch.setenv("CONFIG_TYPE", "config.TestingConfig")
    monkeypatch.setattr(
        "config.TestingConfig.SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{ignored_path.as_posix()}",
    )
    monkeypatch.setattr("config.TestingConfig.CACHE_TYPE", "NullCache")
    monkeypatch.setattr("config.TestingConfig.LOG_WITH_GUNICORN", False)
    file_handler = Mock(side_effect=AssertionError("File logging must be overridden"))
    monkeypatch.setattr(application, "ConcurrentTimedRotatingFileHandler", file_handler)

    app = init_app(
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path.as_posix()}",
            "CACHE_TYPE": "SimpleCache",
            "LOG_WITH_GUNICORN": True,
        }
    )
    with app.app_context():
        try:
            assert Path(db.engine.url.database) == database_path
            assert list(get_existent_magazines()) == []
            cache.set("factory-override", "cached")
            assert cache.get("factory-override") == "cached"
            file_handler.assert_not_called()
        finally:
            cache.clear()
            db.session.remove()
            db.engine.dispose()
    assert not ignored_path.exists()


@pytest.mark.parametrize("overrides", [None, {}])
def test_no_overrides_preserve_selected_configuration(monkeypatch, tmp_path, overrides):
    database_path = tmp_path / "selected.db"
    create_database(database_path)
    monkeypatch.setenv("CONFIG_TYPE", "config.TestingConfig")
    monkeypatch.setattr(
        "config.TestingConfig.SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{database_path.as_posix()}",
    )
    monkeypatch.setattr("config.TestingConfig.LOG_WITH_GUNICORN", True)
    app = init_app() if overrides is None else init_app(overrides)

    with app.app_context():
        try:
            assert app.testing
            assert Path(db.engine.url.database) == database_path
            assert list(get_existent_magazines()) == []
        finally:
            db.session.remove()
            db.engine.dispose()


@pytest.mark.parametrize(
    "config_type, should_warm_up",
    [
        ("config.DevelopmentConfig", True),
        ("config.ProductionConfig", True),
        ("config.TestingConfig", False),
        ("config.DemoConfig", False),
    ],
)
def test_overrides_preserve_selected_configuration_warm_up_policy(
    monkeypatch, tmp_path, config_type, should_warm_up
):
    warm_up = Mock()
    monkeypatch.setenv("CONFIG_TYPE", config_type)
    monkeypatch.setattr(application, "run_warm_up_queries", warm_up)
    app = init_app(
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'unused.db').as_posix()}",
            "CACHE_TYPE": "SimpleCache",
            "LOG_WITH_GUNICORN": True,
        }
    )
    try:
        if should_warm_up:
            warm_up.assert_called_once_with(app)
        else:
            warm_up.assert_not_called()
    finally:
        with app.app_context():
            db.engine.dispose()
