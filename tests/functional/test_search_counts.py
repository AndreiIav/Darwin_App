import pytest

from application import cache, db
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    get_details_for_searched_term_for_specific_magazine,
    get_distinct_magazine_names_and_count_for_searched_term,
    paginate_results,
)


def count_queries(statements):
    return [statement for statement in statements if "count(" in statement.lower()]


@pytest.mark.parametrize("first_filter", [None, "Zulu", "Alpha"])
def test_one_summary_supplies_all_and_filtered_counts(
    search_counts_client, search_sql_statements, first_filter
):
    for index, magazine_filter in enumerate(
        [first_filter, None, "Zulu", "Alpha", None]
    ):
        search_sql_statements.clear()
        query = {"search_box": "bucuresti"}
        if magazine_filter:
            query["magazine_filter"] = magazine_filter

        response = search_counts_client.get("/results/search", query_string=query)

        assert response.status_code == 200
        html = response.get_data(as_text=True)
        expected_total = {None: 9, "Zulu": 8, "Alpha": 1}[magazine_filter]
        assert f'<span class="fw-bold">{expected_total}</span>' in html
        assert "Alpha: 1 result" in html
        assert "Zulu: 8 results" in html
        assert response.data.count(b'data-testid="result"') == min(expected_total, 3)
        counts = count_queries(search_sql_statements)
        assert len(counts) == (1 if index == 0 else 0)
        if counts:
            assert "group by" in counts[0].lower()


def test_cached_counts_follow_normalization_session_fallback_and_pagination(
    search_counts_client, search_sql_statements
):
    first = search_counts_client.get(
        "/results/search", query_string={"search_box": "  bucu<>resti  "}
    )
    assert first.status_code == 200
    assert len(count_queries(search_sql_statements)) == 1

    for query in (
        {"search_box": "bucuresti", "page": 2},
        {"magazine_filter": "Zulu", "page": 3},
        {"page": 3},
    ):
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)
        assert response.status_code == 200
        expected_total = 8 if query.get("magazine_filter") else 9
        assert f'<span class="fw-bold">{expected_total}</span>' in response.get_data(
            as_text=True
        )
        assert not count_queries(search_sql_statements)


def test_different_effective_terms_have_separate_summaries(
    search_counts_client, search_sql_statements
):
    for term, expected_total, expected_counts in (
        ("bucuresti", 9, 1),
        ("unmatched", 1, 1),
        ("bucuresti", 9, 0),
    ):
        search_sql_statements.clear()
        response = search_counts_client.get(
            "/results/search", query_string={"search_box": term}
        )
        assert response.status_code == 200
        assert f'<span class="fw-bold">{expected_total}</span>' in response.get_data(
            as_text=True
        )
        assert len(count_queries(search_sql_statements)) == expected_counts


@pytest.mark.parametrize(
    "query, expected_status, no_results_page",
    [
        ({"search_box": "absent"}, 200, True),
        ({"search_box": "absent", "page": 999}, 200, True),
        ({"search_box": "absent", "magazine_filter": "Zulu"}, 200, False),
        ({"search_box": "unmatched", "magazine_filter": "Alpha"}, 200, False),
        ({"search_box": "bucuresti", "magazine_filter": "Unknown"}, 200, False),
        (
            {"search_box": "bucuresti", "magazine_filter": "Unknown", "page": 2},
            404,
            False,
        ),
        ({"search_box": "absent", "magazine_filter": "Zulu", "page": 2}, 404, False),
        ({"search_box": "bucuresti", "page": 4}, 404, False),
        ({"search_box": "bucuresti", "magazine_filter": "Zulu", "page": 4}, 404, False),
        ({"search_box": "bucuresti", "page": 0}, 404, False),
        ({"search_box": "bucuresti", "page": -1}, 404, False),
        ({"search_box": "bucuresti", "page": "invalid"}, 200, False),
    ],
)
def test_cached_counts_preserve_empty_results_and_page_errors(
    search_counts_client, search_sql_statements, query, expected_status, no_results_page
):
    for request_number in range(2):
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)
        assert response.status_code == expected_status
        assert len(count_queries(search_sql_statements)) == (
            1 if request_number == 0 else 0
        )
        if expected_status == 200:
            assert (b"No results were found for" in response.data) == no_results_page
            if no_results_page:
                if request_number == 1:
                    assert not search_sql_statements
            else:
                assert b'data-testid="pagination"' in response.data
                if query.get("magazine_filter"):
                    assert b'<span class="fw-bold">0</span>' in response.data


def test_legacy_count_entries_are_ignored_without_clearing_other_cache_entries(
    search_counts_client, search_sql_statements
):
    legacy_entries = {
        "bucuresti": 999,
        "Zulu_bucuresti": 999,
        "bucuresti_distinct_magazines_count": [("Zulu", 999)],
    }
    for key, value in legacy_entries.items():
        cache.set(key, value)

    response = search_counts_client.get(
        "/results/search",
        query_string={"search_box": "bucuresti", "magazine_filter": "Zulu"},
    )

    assert response.status_code == 200
    assert b'<span class="fw-bold">8</span>' in response.data
    assert len(count_queries(search_sql_statements)) == 1
    for key, value in legacy_entries.items():
        assert cache.get(key) == value


def test_summary_refreshes_after_five_minutes_and_is_cached_again(
    search_counts_client, search_sql_statements, monkeypatch
):
    now = [1000.0]
    monkeypatch.setattr("cachelib.simple.time", lambda: now[0])
    first = search_counts_client.get(
        "/results/search", query_string={"search_box": "bucuresti"}
    )
    assert b'<span class="fw-bold">9</span>' in first.data
    assert len(count_queries(search_sql_statements)) == 1

    # Model replacement data while retaining the old cached summary.
    with db.engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content VALUES (100, 1, 'bucuresti', 2)"
        )
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content_fts(rowid, magazine_content) "
            "VALUES (100, 'bucuresti')"
        )

    for timestamp, expected_total, expected_counts in (
        (1299.0, 9, 0),
        (1301.0, 10, 1),
        (1302.0, 10, 0),
    ):
        now[0] = timestamp
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search")
        assert response.status_code == 200
        assert f'<span class="fw-bold">{expected_total}</span>' in response.get_data(
            as_text=True
        )
        assert len(count_queries(search_sql_statements)) == expected_counts


@pytest.mark.parametrize(
    "term, total, page, expected_ids, expected_pages, has_prev, has_next",
    [
        ("bucuresti", None, 1, [10, 20, 30], 3, False, True),
        ("bucuresti", 9, 1, [10, 20, 30], 3, False, True),
        ("bucuresti", 9, 2, [40, 50, 60], 3, True, True),
        ("bucuresti", 9, 3, [70, 80, 90], 3, True, False),
        ("bucuresti", 9, 4, [], 3, True, False),
        ("absent", 0, 1, [], 0, False, False),
        ("absent", 0, 2, [], 0, True, False),
    ],
)
def test_pagination_reuses_known_total_and_preserves_navigation(
    search_ordering_app,
    search_sql_statements,
    term,
    total,
    page,
    expected_ids,
    expected_pages,
    has_prev,
    has_next,
):
    results = paginate_results(
        get_details_for_searched_term(term), page, 3, error_out=False, total=total
    )

    assert [row[-1] for row in results] == expected_ids
    assert results.total == (9 if total is None else total)
    assert results.pages == expected_pages
    assert results.has_prev == has_prev
    assert results.has_next == has_next
    assert list(results.iter_pages()) == list(range(1, expected_pages + 1))
    assert len(count_queries(search_sql_statements)) == (1 if total is None else 0)


def test_summary_groups_repeated_magazine_names_without_duplicating_matches(
    search_ordering_app,
):
    with db.engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO magazines VALUES (3, 'Zulu', 'link')")
        conn.exec_driver_sql("INSERT INTO magazine_year VALUES (4, 3, '1930', 'link')")
        conn.exec_driver_sql("INSERT INTO magazine_number VALUES (6, 4, '10', 'link')")
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content VALUES (100, 6, 'bucuresti', 1)"
        )
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content_fts(rowid, magazine_content) "
            "VALUES (100, 'bucuresti')"
        )

    query = get_details_for_searched_term("bucuresti")
    summary = list(get_distinct_magazine_names_and_count_for_searched_term(query))

    assert summary == [("Alpha", 1), ("Zulu", 9)]
    assert sum(count for _, count in summary) == len(list(query)) == 10
    filtered = get_details_for_searched_term_for_specific_magazine(query, "Zulu")
    assert dict(summary)["Zulu"] == len(list(filtered)) == 9
