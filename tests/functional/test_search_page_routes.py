from unittest.mock import Mock

import pytest
from markupsafe import Markup

from application.search_page import search_page_routes


@pytest.mark.parametrize("use_session", [False, True])
@pytest.mark.parametrize("search_data", [None, {"results_payload": "coordinator data"}])
def test_route_delegates_normalized_input_and_renders_coordinator_data(
    search_counts_client, search_sql_statements, monkeypatch, use_session, search_data
):
    query = {"page": "2", "magazine_filter": "Zulu"}
    if use_session:
        with search_counts_client.session_transaction() as stored:
            stored["s_word"] = "  bucu<>resti  "
    else:
        query["search_box"] = "  bucu<>resti  "
    coordinator = Mock(return_value=search_data)
    renderer = Mock(return_value="rendered")
    monkeypatch.setattr(search_page_routes, "get_search_results", coordinator)
    monkeypatch.setattr(search_page_routes, "render_template", renderer)

    response = search_counts_client.get("/results/search", query_string=query)

    assert response.status_code == 200
    assert response.data == b"rendered"
    coordinator.assert_called_once_with("bucuresti", 2, "Zulu")
    if search_data is None:
        renderer.assert_called_once_with(
            "no_results_found.html", searched_term="bucuresti"
        )
    else:
        renderer.assert_called_once_with(
            "search_page.html",
            searched_term="bucuresti",
            magazine_filter="Zulu",
            **search_data,
        )
    with search_counts_client.session_transaction() as stored:
        assert stored["s_word"] == "bucuresti"
    assert not search_sql_statements


class TestSearchInputHandling:
    @pytest.mark.parametrize(
        "stored_session",
        [
            {},
            {"s_word": None},
            {"s_word": 1234},
            {"s_word": ["bucuresti"]},
            {"s_word": {"term": "bucuresti"}},
            {"s_word": ""},
            {"s_word": "   "},
            {"s_word": "abc"},
            {"s_word": "<>/="},
            {"s_word": "a" * 201},
        ],
    )
    def test_missing_parameter_with_invalid_session(
        self, search_client, no_search_work, monkeypatch, stored_session
    ):
        with search_client.session_transaction() as stored:
            stored.update(stored_session)

        if not isinstance(stored_session.get("s_word"), str):

            def unexpected_format(*args, **kwargs):
                pytest.fail("A non-string candidate must not reach the formatter")

            monkeypatch.setattr(
                search_page_routes, "format_search_word", unexpected_format
            )

        response = search_client.get("/results/search")

        assert response.status_code == 200
        assert b"between 4 and 200 characters" in response.data
        with search_client.session_transaction() as stored:
            # The base template may create a CSRF token during rendering.
            assert ("s_word" in stored) == ("s_word" in stored_session)
            assert stored.get("s_word") == stored_session.get("s_word")

    @pytest.mark.parametrize("previous_term", [None, "bucuresti"])
    @pytest.mark.parametrize("term", ["", "   ", "<>/=", "abc", "ab<>c", "a" * 201])
    def test_invalid_explicit_input_preserves_session(
        self, search_client, no_search_work, previous_term, term
    ):
        initial_session = {} if previous_term is None else {"s_word": previous_term}
        with search_client.session_transaction() as stored:
            stored.update(initial_session)

        response = search_client.get(
            "/results/search", query_string={"search_box": term}
        )

        assert response.status_code == 200
        assert b"between 4 and 200 characters" in response.data
        with search_client.session_transaction() as stored:
            assert ("s_word" in stored) == ("s_word" in initial_session)
            assert stored.get("s_word") == initial_session.get("s_word")

    @pytest.mark.parametrize(
        "term, normalized",
        [
            ("zzzz", "zzzz"),
            ("z" * 200, "z" * 200),
            ("  " + "z" * 200 + "  ", "z" * 200),
            ("  Bucu<>resti  ", "Bucuresti"),
            ("Victor   Babeș", "Victor Babeș"),
            ("-_.,„!?;:'", "-_.,„!?;:'"),
        ],
    )
    def test_valid_explicit_input_is_normalized_before_storage(
        self, search_client, term, normalized
    ):
        with search_client.session_transaction() as stored:
            stored["s_word"] = 1234

        response = search_client.get(
            "/results/search", query_string={"search_box": term}
        )

        assert response.status_code == 200
        assert b"between 4 and 200 characters" not in response.data
        with search_client.session_transaction() as stored:
            assert stored["s_word"] == normalized

    @pytest.mark.parametrize(
        "query, expected_status",
        [
            ({}, 200),
            ({"page": 2}, 200),
            ({"magazine_filter": "Atlas"}, 200),
            ({"magazine_filter": "Atlas", "page": 2}, 200),
            ({"page": 3}, 404),
            ({"magazine_filter": "Atlas", "page": 3}, 404),
        ],
    )
    def test_session_fallback_matches_explicit_search(
        self, search_client, query, expected_status
    ):
        explicit = search_client.get(
            "/results/search", query_string={"search_box": "Bucuresti", **query}
        )
        with search_client.session_transaction() as stored:
            stored["s_word"] = "  Bucu<>resti  "

        fallback = search_client.get("/results/search", query_string=query)

        assert fallback.status_code == explicit.status_code == expected_status
        assert fallback.data == explicit.data
        with search_client.session_transaction() as stored:
            assert stored["s_word"] == "Bucuresti"

    def test_filtered_counts_follow_the_effective_session_term(self, search_client):
        magazine_filter = "Atlas"
        for term, expected_count in [("bucuresti", 3), ("fotbal", 1)]:
            explicit = search_client.get(
                "/results/search",
                query_string={"search_box": term, "magazine_filter": magazine_filter},
            )
            assert explicit.status_code == 200
            assert (
                f'<span class="fw-bold">{expected_count}</span>'
                in explicit.get_data(as_text=True)
            )
            for _ in range(2):
                fallback = search_client.get(
                    "/results/search", query_string={"magazine_filter": magazine_filter}
                )
                assert fallback.status_code == 200
                assert fallback.data == explicit.data

    def test_invalid_submission_does_not_replace_last_valid_search(self, search_client):
        valid = search_client.get(
            "/results/search", query_string={"search_box": "bucuresti"}
        )
        invalid = search_client.get("/results/search", query_string={"search_box": ""})
        resumed = search_client.get("/results/search")

        assert valid.status_code == invalid.status_code == resumed.status_code == 200
        assert b"between 4 and 200 characters" in invalid.data
        assert resumed.data == valid.data

    def test_repeated_search_parameter_keeps_first_value(self, search_client):
        response = search_client.get(
            "/results/search",
            query_string=[("search_box", "bucuresti"), ("search_box", "abc")],
        )

        assert response.status_code == 200
        with search_client.session_transaction() as stored:
            assert stored["s_word"] == "bucuresti"


# Tests for /results/
def test_get_results_page(test_corpus_client):
    s_word = "Bucuresti"
    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": s_word}
    )

    assert response.status_code == 200
    assert b"New search" in response.data
    assert b"Filter by magazine" in response.data


@pytest.mark.parametrize(
    "term, magazine, expected",
    [
        ("fotbal", None, "1 result for “fotbal”"),
        ("bucuresti", "Orion", "1 result for “bucuresti” in Orion"),
        ("bucuresti", "Atlas", "3 results for “bucuresti” in Atlas"),
        ("bucuresti", "Unknown", "0 results for “bucuresti” in Unknown"),
    ],
)
def test_result_heading(test_corpus_client, term, magazine, expected):
    query = {"search_box": term}
    if magazine:
        query["magazine_filter"] = magazine
    response = test_corpus_client.get("/results/search", query_string=query)

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    heading = html[html.index("<h1") : html.index("</h1>")]
    assert Markup(heading).striptags() == expected


def test_post_results_page(test_corpus_client):
    s_word = "Victor+Babeș"
    response = test_corpus_client.post(
        "/results/search", query_string={"search_box": s_word}
    )

    assert response.status_code == 405


@pytest.mark.parametrize(
    "page, expected_preview",
    [
        (1, "La <mark>Bucuresti</mark> se discuta despre scoala."),
        (2, "Stiri din <mark>București</mark> si din tara."),
        (4, "<mark>Bucuresti</mark> are o biblioteca noua."),
    ],
)
def test_get_results_page_pagination_existent_page(
    test_corpus_client, monkeypatch, page, expected_preview
):
    monkeypatch.setitem(test_corpus_client.application.config, "RESULTS_PER_PAGE", 1)
    s_word = "Bucuresti"
    response = test_corpus_client.get(
        "/results/search",
        query_string={"search_box": s_word, "page": page},
    )

    assert response.status_code == 200
    assert b"New search" in response.data
    assert b"Filter by magazine" in response.data
    assert response.data.count(b'data-testid="result"') == 1
    assert expected_preview in response.get_data(as_text=True)


def test_get_results_page_pagination_not_existent_page(test_corpus_client):
    s_word = "Bucuresti"
    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": s_word, "page": 3}
    )

    assert response.status_code == 404


def test_get_results_page_with_magazine_filter_first_page(test_corpus_client):
    s_word = "Bucuresti"
    magazine_filter = "Atlas"

    response = test_corpus_client.get(
        "/results/search",
        query_string={"magazine_filter": magazine_filter, "search_box": s_word},
    )

    assert response.status_code == 200
    assert b"New search" in response.data
    assert b"All results" in response.data


@pytest.mark.parametrize(
    "page, expected_preview",
    [(2, "Stiri din <mark>București</mark>"), (3, "Andrei Mocioni viziteaza")],
)
def test_get_results_page_with_magazine_filter_pagination_existent_page(
    test_corpus_client, monkeypatch, page, expected_preview
):
    monkeypatch.setitem(test_corpus_client.application.config, "RESULTS_PER_PAGE", 1)
    s_word = "Bucuresti"
    magazine_filter = "Atlas"

    response = test_corpus_client.get(
        "/results/search",
        query_string={
            "magazine_filter": magazine_filter,
            "search_box": s_word,
            "page": page,
        },
    )

    assert response.status_code == 200
    assert b"New search" in response.data
    assert b"All results" in response.data
    assert response.data.count(b'data-testid="result"') == 1
    assert expected_preview in response.get_data(as_text=True)


def test_get_results_page_with_magazine_filter_pagination_not_existent_page(
    test_corpus_client, monkeypatch
):
    monkeypatch.setitem(test_corpus_client.application.config, "RESULTS_PER_PAGE", 1)
    s_word = "Bucuresti"
    magazine_filter = "Atlas"
    page = 4

    response = test_corpus_client.get(
        "/results/search",
        query_string={
            "magazine_filter": magazine_filter,
            "search_box": s_word,
            "page": page,
        },
    )

    assert response.status_code == 404


def test_get_results_page_with_accepted_special_characters(test_corpus_client):
    s_word = "-_.,„!?;:'"
    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": s_word}
    )

    assert response.status_code == 200
    assert b"No matches found for" in response.data


def test_get_results_page_with_unaccepted_special_characters(test_corpus_client):
    s_word = r"()&/\|~{}[]+=<>"

    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": s_word}
    )

    assert response.status_code == 200
    assert b"Enter a search term between 4 and 200 characters." in response.data


@pytest.mark.parametrize(
    "content, expected_preview",
    [
        pytest.param(
            "București <script>alert(1)</script><img src=x onerror='alert(1)'> "
            "&amp; [...]",
            "<mark>București</mark> &lt;script&gt;alert(1)&lt;/script&gt;"
            "&lt;img src=x onerror=&#39;alert(1)&#39;&gt; "
            "&amp;amp; <b><i>[...]</i></b>",
            id="escaped-ocr-with-formatting",
        ),
        pytest.param("", "preview not available", id="missing-preview"),
    ],
)
def test_get_results_page_renders_safe_previews(
    test_corpus_client, monkeypatch, content, expected_preview
):
    monkeypatch.setitem(test_corpus_client.application.config, "RESULTS_PER_PAGE", 2)
    monkeypatch.setattr(
        "application.search_page.search_service.get_magazine_content_details_for_page_ids",
        lambda page_ids: {page_id: content for page_id in page_ids},
    )

    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": "bucuresti"}
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert html.count('data-testid="preview_content"') == 2
    assert html.count(expected_preview) == 2
    assert "<img" not in html
    assert "<script>alert(1)</script>" not in html
