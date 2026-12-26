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
    def test_get_details_for_searched_term_gets_correct_data(self, test_client):
        s_word = "fotbal"
        expected_magazine_name = "Amicul Şcoalei (1925-1935)"
        expected_year = "ANUL 1930"
        expected_number = "Nr.23-24"
        expected_page = 8
        expected_link = "https://documente.bcucluj.ro/web/bibdigit/periodice/amiculscoalei/1930/BCUCLUJ_FP_279091_1930_006_023_024.pdf"
        expected_rowid = 10708

        details_for_searched_term = get_details_for_searched_term(s_word)

        for name, year, number, page, link, rowid in details_for_searched_term:
            assert name == expected_magazine_name
            assert year == expected_year
            assert number == expected_number
            assert page == expected_page
            assert link == expected_link
            assert rowid == expected_rowid

    def test_type_of_get_details_for_searched_term(self, test_client):
        s_word = "fotbal"
        details_for_searched_term = get_details_for_searched_term(s_word)

        assert isinstance(details_for_searched_term, flask_sqlalchemy.query.Query)

    def test_response_details_of_get_details_for_searched_term(self, test_client):
        s_word = "fotbal"
        details_for_searched_term = get_details_for_searched_term(s_word)

        assert len(list(details_for_searched_term)) == 1

        for row in details_for_searched_term:
            assert len(row) == 6

        for name, year, number, page, link, rowid in details_for_searched_term:
            assert isinstance(name, str)
            assert isinstance(year, str)
            assert isinstance(number, str)
            assert isinstance(page, int)
            assert isinstance(link, str)
            assert isinstance(rowid, int)


# Tests for get_distinct_magazine_names_and_count_for_searched_term
class TestGetDistinctMagazineNamesAndCountForSearchedTerm:
    def test_type_of_get_distinct_magazine_names_and_count_for_searched_term(
        self, test_client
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
        self, test_client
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
            ("Albina (1866-1876)", 26),
            ("Amicul Şcoalei (1925-1935)", 186),
        ]

        assert list(magazine_names_and_count) == expected_result


# Tests for get_details_for_searched_term_for_specific_magazine
class TestGetDetailsForSpecificMagazineForSearchedTerm:
    def test_instance_of_get_details_for_specific_magazinese_for_searched_term(
        self,
        test_client,
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be filtered
        details_for_searched_term = get_details_for_searched_term(s_word)
        magazine_filter = "Albina (1866-1876)"

        details_for_searched_term_specific_magazine = (
            get_details_for_searched_term_for_specific_magazine(
                details_for_searched_term, magazine_filter
            )
        )

        assert isinstance(
            details_for_searched_term_specific_magazine, flask_sqlalchemy.query.Query
        )

    def test_filtering_works_for_get_details_for_searched_term_for_specific_magazine(
        self,
        test_client,
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be filtered
        details_for_searched_term = get_details_for_searched_term(s_word)
        magazine_filter = "Albina (1866-1876)"

        details_for_searched_term_for_specific_magazine = (
            get_details_for_searched_term_for_specific_magazine(
                details_for_searched_term, magazine_filter
            )
        )

        assert len(list(details_for_searched_term_for_specific_magazine)) == 26

        for row in details_for_searched_term_for_specific_magazine:
            assert row[0] == magazine_filter


# Tests for paginate_results
class TestPaginateResults:
    def test_type_of_paginate_results(self, test_client):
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

    pages = [1, 22]

    @pytest.mark.parametrize("pages", pages)
    def test_paginate_results_returns_correct_page(self, test_client, pages):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = pages
        per_page = current_app.config["RESULTS_PER_PAGE"]
        error_out = False

        paginated_details_for_searched_word = paginate_results(
            details_for_searched_term, page, per_page, error_out
        )

        assert paginated_details_for_searched_word.page == page

    results_per_page = [1, 10, 11, 200]

    @pytest.mark.parametrize("per_page", results_per_page)
    def test_paginate_results_returns_correct_number_of_results_per_page(
        self, test_client, per_page
    ):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 1
        per_page = per_page
        error_out = False

        paginated_details_for_searched_word = paginate_results(
            details_for_searched_term, page, per_page, error_out
        )

        assert len(paginated_details_for_searched_word.items) == per_page

    def test_paginate_results_error_out_true_not_existing_page(self, test_client):
        s_word = "Bucuresti"
        # get a flask_sqlalchemy.query.Query object to be paginated
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 2000
        per_page = 10
        error_out = True

        with pytest.raises(werkzeug.exceptions.NotFound) as err:
            paginate_results(details_for_searched_term, page, per_page, error_out)

        assert "404 Not Found" in str(err.value)

    def test_paginate_results_error_out_false_not_existing_page(self, test_client):
        s_word = "Bucuresti"
        details_for_searched_term = get_details_for_searched_term(s_word)
        page = 2000
        per_page = 10
        error_out = False

        paginate_results(details_for_searched_term, page, per_page, error_out)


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
    def test_get_magazine_content_details_with_no_parameter_passed(self, test_client):
        assert get_magazine_content_details() == ""

    invalid_parameters = ["a", False, 3.14]

    @pytest.mark.parametrize("invalid_parameters", invalid_parameters)
    def test_get_magazine_content_details_with_invalid_parameters_type(
        self,
        test_client,
        invalid_parameters,
    ):
        assert get_magazine_content_details(invalid_parameters) == ""

    def test_get_magazine_content_details_with_inexistent_rowid(self, test_client):
        assert get_magazine_content_details(0) == ""

    def test_get_magazine_content_details_with_existent_rowid(self, test_client):
        page_id = 1989
        content_details = get_magazine_content_details(page_id)

        assert len(content_details) == 11544
        assert " si romanii remanu espusi fatalităţilor!" in content_details
