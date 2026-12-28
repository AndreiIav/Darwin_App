import flask_sqlalchemy
import pytest

from application.home.home_data_repository import (
    get_existent_magazines,
    get_magazine_details,
    get_magazine_name,
)


# Tests for get_existent_magazines()
class TestGetExistentMagazines:
    def test_content_of_get_existent_magazines(self, test_corpus_client):
        assert list(get_existent_magazines()) == [("Atlas", 20), ("Orion", 10)]

    def test_instance_of_get_existent_magazines(self, test_corpus_client):
        assert isinstance(get_existent_magazines(), flask_sqlalchemy.query.Query)

    def test_length_of_get_existent_magazines(self, test_corpus_client):
        assert len(list(get_existent_magazines())) == 2


# Tests for get_magazine_name()
class TestGetMagazineName:
    @pytest.mark.parametrize(
        "magazine_id, expected_name", [(20, "Atlas"), (10, "Orion")]
    )
    def test_get_magazine_name_with_existent_magazine_id(
        self, test_corpus_client, magazine_id, expected_name
    ):
        assert get_magazine_name(magazine_id) == expected_name

    def test_get_magazine_name_with_non_existent_magazine_id(self, test_corpus_client):
        assert get_magazine_name(999) is None
        assert get_magazine_name("999") is None

    def test_get_magazine_name_with_no_parameter_passed(self, test_corpus_client):
        assert get_magazine_name() is None

    invalid_magazine_id_input = ["a", True, 1.23, None, "33"]

    @pytest.mark.parametrize("invalid_magazine_id", invalid_magazine_id_input)
    def test_get_magazine_name_with_invalid_data_types_parameters(
        self, test_corpus_client, invalid_magazine_id
    ):
        assert get_magazine_name(invalid_magazine_id) is None

    def test_get_magazine_name_if_OverflowError_returns_None(self, test_corpus_client):
        assert get_magazine_name(99999999999999999999) is None


# Tests for get_magazine_details()
class TestGetMagazineDetails:
    @pytest.mark.parametrize(
        "magazine_id, expected_details",
        [
            (20, [("1930", 2, 3), ("1931", 1, 1)]),
            (10, [("1930", 1, 1)]),
        ],
    )
    def test_get_magazine_details_with_existent_magazine_id(
        self, test_corpus_client, magazine_id, expected_details
    ):
        assert list(get_magazine_details(magazine_id)) == expected_details

    def test_get_magazine_details_with_not_existent_magazine_id(
        self, test_corpus_client
    ):
        assert len(list(get_magazine_details(999))) == 0

    def test_get_magazine_details_with_no_parameter_passed(self, test_corpus_client):
        assert len(list(get_magazine_details())) == 0

    invalid_magazine_id_input = ["a", True, 1.23, None]

    @pytest.mark.parametrize("invalid_magazine_id", invalid_magazine_id_input)
    def test_get_magazine_details_with_invalid_data_types_parameters(
        self, test_corpus_client, invalid_magazine_id
    ):
        assert len(list(get_magazine_details(invalid_magazine_id))) == 0
