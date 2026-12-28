from pathlib import Path

from application import db
from application.home.home_data_repository import (
    get_existent_magazines,
    get_magazine_details,
)
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    get_distinct_magazine_names_and_count_for_searched_term,
    get_magazine_content_details,
)


def test_corpus_uses_temporary_storage_and_complete_schema(test_corpus_app):
    app = test_corpus_app
    with app.app_context():
        assert Path(db.engine.url.database).parent == app.config["DATABASE_FOLDER"]
        assert app.testing
        assert app.config["CACHE_TYPE"] == "SimpleCache"
        assert app.config["LOG_WITH_GUNICORN"] is True
        with db.engine.connect() as conn:
            assert conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
            assert (
                conn.exec_driver_sql(
                    "SELECT count(*) FROM magazine_number_content"
                ).scalar_one()
                == 5
            )
            assert (
                conn.exec_driver_sql(
                    "SELECT count(*) FROM magazine_number_content_fts"
                ).scalar_one()
                == 5
            )


def test_corpus_has_known_magazines_and_derived_summaries(test_corpus_client):
    assert list(get_existent_magazines()) == [("Atlas", 20), ("Orion", 10)]
    assert list(get_magazine_details(20)) == [("1930", 2, 3), ("1931", 1, 1)]
    assert list(get_magazine_details(10)) == [("1930", 1, 1)]


def test_corpus_indexes_diacritics_and_keeps_search_associations(
    test_corpus_client,
):
    matches = get_details_for_searched_term("bucuresti")
    assert [row[-1] for row in matches] == [41, 43, 44, 45]
    assert list(get_distinct_magazine_names_and_count_for_searched_term(matches)) == [
        ("Atlas", 3),
        ("Orion", 1),
    ]
    assert list(get_details_for_searched_term("fotbal")) == [
        ("Atlas", "1930", "Nr.1", 2, "https://example.invalid/atlas/1930/1.pdf", 42)
    ]
    assert [row[-1] for row in get_details_for_searched_term("presa_locala")] == [42]
    assert list(get_details_for_searched_term("locala")) == []
    assert (
        get_magazine_content_details(42) == "Un articol despre fotbal si presa_locala."
    )


def test_corpus_serves_home_and_details_through_real_factory(test_corpus_client):
    response = test_corpus_client.get("/")
    assert response.status_code == 200
    assert b"Atlas" in response.data
    assert b"Orion" in response.data

    response = test_corpus_client.get("/magazine_details?magazine_id=20")
    assert response.status_code == 200
    assert b"Atlas" in response.data
    assert b"1930" in response.data
    assert b"1931" in response.data


def test_corpus_supports_search_pagination_filtering_and_previews(
    test_corpus_client,
):
    client = test_corpus_client
    for query, expected_count in (
        ({"search_box": "bucuresti"}, 2),
        ({"search_box": "bucuresti", "page": 2}, 2),
        ({"search_box": "bucuresti", "magazine_filter": "Atlas", "page": 2}, 1),
    ):
        response = client.get("/results/search", query_string=query)
        assert response.status_code == 200
        assert response.data.count(b'data-testid="result"') == expected_count
        assert response.data.count(b'data-testid="preview_content"') == expected_count
        assert b"<mark>" in response.data

    assert (
        client.get(
            "/results/search", query_string={"search_box": "bucuresti", "page": 3}
        ).status_code
        == 404
    )
