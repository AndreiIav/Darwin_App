import pytest


# Tests for "/" page
def test_get_home_page(test_corpus_client):
    response = test_corpus_client.get("/")

    assert response.status_code == 200
    assert b"Please enter a search term" in response.data


# Tests for "/magazine_details" page
@pytest.mark.parametrize("magazine_id, expected_name", [(20, "Atlas"), (10, "Orion")])
def test_get_magazine_details_page(test_corpus_client, magazine_id, expected_name):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": magazine_id}
    )

    assert response.status_code == 200
    assert expected_name in response.get_data(as_text=True)


invalid_magazine_id_input = ["a", True, 1.23, None, "33"]


@pytest.mark.parametrize("invalid_magazine_id", invalid_magazine_id_input)
def test_get_magazine_details_page_with_invalid_magazine_id_parameter(
    test_corpus_client, invalid_magazine_id
):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": invalid_magazine_id}
    )

    assert response.status_code == 404


# Tests for "/about" page
def test_get_about_page(test_corpus_client):
    response = test_corpus_client.get("/about")

    assert response.status_code == 200
    assert b"About" in response.data
