import pytest
from flask import has_request_context
from werkzeug.exceptions import NotFound

from application import db
from application.search_page.search_service import get_search_results


@pytest.mark.parametrize(
    "magazine_filter, page, expected_ids, expected_total",
    [
        (None, 2, [40, 50, 60], 9),
        ("Zulu", 2, [90, 30, 50], 8),
        ("Alpha", 1, [60], 1),
    ],
)
def test_coordinator_returns_complete_results_without_an_http_request(
    search_counts_client,
    search_sql_statements,
    magazine_filter,
    page,
    expected_ids,
    expected_total,
):
    assert not has_request_context()
    for request_number in range(2):
        search_sql_statements.clear()
        data = get_search_results("bucuresti", page, magazine_filter)

        results = data["details_for_searched_term"]
        assert [row[-1] for row in results] == expected_ids
        assert (
            data["details_for_searched_term_length"] == results.total == expected_total
        )
        assert data["distinct_magazines_and_count"] == [("Alpha", 1), ("Zulu", 8)]
        assert data["previews"] == [
            [page_id, "<mark>bucuresti</mark>"] for page_id in expected_ids
        ]
        assert results.page == page
        assert results.per_page == 3
        assert results.pages == (expected_total + 2) // 3
        assert len(search_sql_statements) == (3 if request_number == 0 else 2)


def test_coordinator_returns_none_only_for_unfiltered_no_matches(
    search_counts_client, search_sql_statements
):
    for request_number in range(2):
        search_sql_statements.clear()
        assert get_search_results("absent", 999) is None
        assert len(search_sql_statements) == (1 if request_number == 0 else 0)


@pytest.mark.parametrize(
    "term, magazine_filter", [("bucuresti", "Unknown"), ("unmatched", "Alpha")]
)
def test_coordinator_retains_empty_filtered_pagination(
    search_counts_client, search_sql_statements, term, magazine_filter
):
    for request_number in range(2):
        search_sql_statements.clear()
        data = get_search_results(term, 1, magazine_filter)

        results = data["details_for_searched_term"]
        assert results.items == []
        assert data["details_for_searched_term_length"] == results.total == 0
        assert results.pages == 0
        assert not results.has_next
        assert data["previews"] == []
        assert len(search_sql_statements) == (2 if request_number == 0 else 1)


@pytest.mark.parametrize(
    "magazine_filter, page", [(None, 4), ("Zulu", 4), ("Unknown", 2)]
)
def test_coordinator_preserves_page_errors_without_loading_previews(
    search_counts_client, search_sql_statements, magazine_filter, page
):
    for request_number in range(2):
        search_sql_statements.clear()
        with pytest.raises(NotFound):
            get_search_results("bucuresti", page, magazine_filter)
        assert len(search_sql_statements) == (2 if request_number == 0 else 1)


def test_coordinator_uses_configured_page_size_and_error_policy(
    search_counts_client, search_sql_statements, monkeypatch
):
    monkeypatch.setitem(search_counts_client.application.config, "RESULTS_PER_PAGE", 2)
    monkeypatch.setitem(search_counts_client.application.config, "ERROR_OUT", False)

    data = get_search_results("bucuresti", 99)

    results = data["details_for_searched_term"]
    assert results.page == 99
    assert results.per_page == 2
    assert results.pages == 5
    assert results.total == data["details_for_searched_term_length"] == 9
    assert results.items == data["previews"] == []
    assert len(search_sql_statements) == 2


def test_coordinator_formats_multiword_queries_but_highlights_the_normalized_term(
    search_counts_client, search_sql_statements
):
    with db.engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content VALUES (100, 1, 'Andrei Mocioni', 2)"
        )
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content_fts(rowid, magazine_content) "
            "VALUES (100, 'Andrei Mocioni')"
        )
    search_sql_statements.clear()

    data = get_search_results("andrei mocioni", 1)

    assert data["details_for_searched_term_length"] == 1
    assert [row[-1] for row in data["details_for_searched_term"]] == [100]
    assert data["previews"] == [[100, "<mark>Andrei Mocioni</mark>"]]
    assert len(search_sql_statements) == 3
