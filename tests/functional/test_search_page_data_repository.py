import flask_sqlalchemy
import pytest
import werkzeug
from flask import current_app

from application.models import MagazineNumberContent
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    get_details_for_searched_term_for_specific_magazine,
    get_distinct_magazine_names_and_count_for_searched_term,
    get_magazine_content_details,
    get_magazine_content_details_for_page_ids,
    paginate_results,
)


@pytest.mark.parametrize(
    "magazine_filter, expected_ids",
    [
        (None, [10, 20, 30, 40, 50, 60, 70, 80, 90]),
        ("Zulu", [20, 70, 80, 90, 30, 50, 40, 10]),
    ],
)
class TestSearchResultOrdering:
    def test_results_follow_the_agreed_order(
        self, search_ordering_app, magazine_filter, expected_ids
    ):
        query = get_details_for_searched_term("bucuresti")
        if magazine_filter:
            query = get_details_for_searched_term_for_specific_magazine(
                query, magazine_filter
            )

        assert [row[-1] for row in query] == expected_ids

    @pytest.mark.parametrize("per_page", [1, 3, 5])
    def test_pagination_preserves_order_without_gaps_or_duplicates(
        self, search_ordering_app, magazine_filter, expected_ids, per_page
    ):
        page_count = (len(expected_ids) + per_page - 1) // per_page

        for _ in range(2):
            actual_ids = []
            for page in range(1, page_count + 1):
                query = get_details_for_searched_term("bucuresti")
                if magazine_filter:
                    query = get_details_for_searched_term_for_specific_magazine(
                        query, magazine_filter
                    )
                results = paginate_results(query, page, per_page, error_out=True)
                page_ids = [row[-1] for row in results]

                start = (page - 1) * per_page
                assert page_ids == expected_ids[start : start + per_page]
                actual_ids.extend(page_ids)

            assert actual_ids == expected_ids
            assert len(actual_ids) == len(set(actual_ids))


def test_filtered_order_replaces_existing_base_query_order(search_ordering_app):
    query = get_details_for_searched_term("bucuresti").order_by(None)
    query = query.order_by(MagazineNumberContent.id.desc())

    filtered = get_details_for_searched_term_for_specific_magazine(query, "Zulu")

    assert [row[-1] for row in filtered] == [20, 70, 80, 90, 30, 50, 40, 10]


# Tests for get_details_for_searched_term
class TestGetDetailsForSearchedTerm:
    def test_get_details_for_searched_term_gets_correct_data(self, test_corpus_client):
        assert list(get_details_for_searched_term("fotbal")) == [
            ("Atlas", "1930", "Nr.1", 2, "https://example.invalid/atlas/1930/1.pdf", 42)
        ]

    def test_type_of_get_details_for_searched_term(self, test_corpus_client):
        s_word = "fotbal"
        details_for_searched_term = get_details_for_searched_term(s_word)

        assert isinstance(details_for_searched_term, flask_sqlalchemy.query.Query)

    def test_response_details_of_get_details_for_searched_term(
        self, test_corpus_client
    ):
        s_word = "fotbal"
        details_for_searched_term = list(get_details_for_searched_term(s_word))

        assert len(details_for_searched_term) == 1
        assert len(details_for_searched_term[0]) == 6
        name, year, number, page, link, rowid = details_for_searched_term[0]
        assert isinstance(name, str)
        assert isinstance(year, str)
        assert isinstance(number, str)
        assert isinstance(page, int)
        assert isinstance(link, str)
        assert isinstance(rowid, int)


# Tests for get_distinct_magazine_names_and_count_for_searched_term
class TestGetDistinctMagazineNamesAndCountForSearchedTerm:
    def test_type_of_get_distinct_magazine_names_and_count_for_searched_term(
        self, test_corpus_client
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object with all details for
        # a searched term to be grouped and counted
        details_for_searched_term = get_details_for_searched_term(s_word)

        magazine_names_and_count = (
            get_distinct_magazine_names_and_count_for_searched_term(
                details_for_searched_term
            )
        )

        assert isinstance(magazine_names_and_count, flask_sqlalchemy.query.Query)

    def test_get_distinct_magazine_names_and_count_for_searched_term_gets_correct_data(
        self, test_corpus_client
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object with all details for
        # a searched term to be grouped and counted
        details_for_searched_term = get_details_for_searched_term(s_word)

        magazine_names_and_count = (
            get_distinct_magazine_names_and_count_for_searched_term(
                details_for_searched_term
            )
        )
        expected_result = [
            ("Atlas", 3),
            ("Orion", 1),
        ]

        assert list(magazine_names_and_count) == expected_result


# Tests for get_details_for_searched_term_for_specific_magazine
class TestGetDetailsForSpecificMagazineForSearchedTerm:
    def test_instance_of_get_details_for_specific_magazinese_for_searched_term(
        self,
        test_corpus_client,
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be filtered
        details_for_searched_term = get_details_for_searched_term(s_word)
        magazine_filter = "Atlas"

        details_for_searched_term_specific_magazine = (
            get_details_for_searched_term_for_specific_magazine(
                details_for_searched_term, magazine_filter
            )
        )

        assert isinstance(
            details_for_searched_term_specific_magazine, flask_sqlalchemy.query.Query
        )

    @pytest.mark.parametrize(
        "magazine_filter, expected_ids",
        [("Atlas", [41, 43, 44]), ("Orion", [45]), ("Unknown", [])],
    )
    def test_filtering_works_for_get_details_for_searched_term_for_specific_magazine(
        self,
        test_corpus_client,
        magazine_filter,
        expected_ids,
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be filtered
        details_for_searched_term = get_details_for_searched_term(s_word)
        details_for_searched_term_for_specific_magazine = (
            get_details_for_searched_term_for_specific_magazine(
                details_for_searched_term, magazine_filter
            )
        )

        rows = list(details_for_searched_term_for_specific_magazine)
        assert [row[-1] for row in rows] == expected_ids
        assert [row[0] for row in rows] == [magazine_filter] * len(expected_ids)


# Tests for paginate_results
class TestPaginateResults:
    def test_type_of_paginate_results(self, test_corpus_client):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 1
        per_page = current_app.config["RESULTS_PER_PAGE"]
        error_out = False

        paginated_details_for_searched_word = paginate_results(
            details_for_searched_term, page, per_page, error_out
        )

        assert isinstance(
            paginated_details_for_searched_word,
            flask_sqlalchemy.pagination.QueryPagination,
        )

    @pytest.mark.parametrize("page, expected_ids", [(1, [41, 43, 44]), (2, [45])])
    def test_paginate_results_returns_correct_page(
        self, test_corpus_client, page, expected_ids
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        per_page = 3
        error_out = False

        paginated_details_for_searched_word = paginate_results(
            details_for_searched_term, page, per_page, error_out
        )

        assert paginated_details_for_searched_word.page == page
        assert paginated_details_for_searched_word.pages == 2
        assert paginated_details_for_searched_word.total == 4
        assert [
            row[-1] for row in paginated_details_for_searched_word.items
        ] == expected_ids

    @pytest.mark.parametrize(
        "per_page, expected_ids",
        [(1, [41]), (2, [41, 43]), (3, [41, 43, 44]), (200, [41, 43, 44, 45])],
    )
    def test_paginate_results_returns_correct_number_of_results_per_page(
        self, test_corpus_client, per_page, expected_ids
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 1
        error_out = False

        paginated_details_for_searched_word = paginate_results(
            details_for_searched_term, page, per_page, error_out
        )

        assert [
            row[-1] for row in paginated_details_for_searched_word.items
        ] == expected_ids

    def test_paginate_results_error_out_true_not_existing_page(
        self, test_corpus_client
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 3
        per_page = 3
        error_out = True

        with pytest.raises(werkzeug.exceptions.NotFound) as err:
            paginate_results(details_for_searched_term, page, per_page, error_out)

        assert "404 Not Found" in str(err.value)

    def test_paginate_results_error_out_false_not_existing_page(
        self, test_corpus_client
    ):
        s_word = "Bucuresti"
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 3
        per_page = 3
        error_out = False

        results = paginate_results(details_for_searched_term, page, per_page, error_out)
        assert results.items == []
        assert results.page == 3
        assert results.pages == 2
        assert results.total == 4


# Tests for get_magazine_content_details
@pytest.mark.parametrize(
    "page_ids, expected_content, query_count",
    [
        ([], {}, 0),
        (iter([]), {}, 0),
        ([12345], {}, 1),
        ([90, 10, 5], {10: "bucuresti", 90: "bucuresti", 5: "unmatched"}, 1),
        ([90, 10, 90, 12345], {10: "bucuresti", 90: "bucuresti"}, 1),
        (iter([90, 10]), {10: "bucuresti", 90: "bucuresti"}, 1),
    ],
)
def test_batch_content_lookup_reads_only_requested_pages_in_one_query(
    search_ordering_app, search_sql_statements, page_ids, expected_content, query_count
):
    assert get_magazine_content_details_for_page_ids(page_ids) == expected_content
    assert len(search_sql_statements) == query_count


def test_single_page_content_lookup_fetches_existing_content_once(
    search_ordering_app, search_sql_statements
):
    assert get_magazine_content_details(10) == "bucuresti"
    assert len(search_sql_statements) == 1


class TestGetMagazineContentDetails:
    def test_get_magazine_content_details_with_no_parameter_passed(
        self, test_corpus_client
    ):
        assert get_magazine_content_details() == ""

    invalid_parameters = ["a", False, 3.14]

    @pytest.mark.parametrize("invalid_parameters", invalid_parameters)
    def test_get_magazine_content_details_with_invalid_parameters_type(
        self,
        test_corpus_client,
        invalid_parameters,
    ):
        assert get_magazine_content_details(invalid_parameters) == ""

    def test_get_magazine_content_details_with_inexistent_rowid(
        self, test_corpus_client
    ):
        assert get_magazine_content_details(0) == ""

    def test_get_magazine_content_details_with_existent_rowid(self, test_corpus_client):
        page_id = 43
        content_details = get_magazine_content_details(page_id)

        assert content_details == "Stiri din București si din tara."
