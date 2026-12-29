import pytest


def test_404_response_in_magazine_details_page_because_magazine_id_is_not_found(
    test_corpus_client,
):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": 0}
    )

    assert response.status_code == 404


def test_404_response_in_magazine_details_page_because_ValueError_is_raised(
    test_corpus_client,
):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": "a"}
    )

    assert response.status_code == 404


def test_404_response_in_magazine_details_page_because_TypeError_is_raised(
    test_corpus_client,
):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": []}
    )

    assert response.status_code == 404


@pytest.mark.parametrize("incorrect_input", ["a", "abc", "a" * 201])
def test_invalid_length_shows_guidance(test_corpus_client, incorrect_input):
    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": incorrect_input}
    )

    assert response.status_code == 200
    assert b"Check your search term" in response.data
    assert b"Enter a search term between 4 and 200 characters." in response.data
    assert b"No matches found" not in response.data
    assert b"Back to search" in response.data


def test_no_results_found_in_search_page_due_to_not_found_term(test_corpus_client):
    term = "supercalifragilistic"
    response = test_corpus_client.get(
        "/results/search", query_string={"search_box": term}
    )

    assert response.status_code == 200
    assert f"No matches found for “{term}”." in response.get_data(as_text=True)
    assert b"Check the spelling or try another phrase." in response.data
    assert b"between 4 and 200 characters" not in response.data
    assert b"Back to search" in response.data


@pytest.mark.parametrize(
    "method, path, status, heading",
    [
        ("GET", "/missing", 404, "Page not found"),
        ("GET", "/magazine_details?magazine_id=0", 404, "Page not found"),
        ("POST", "/results/search", 405, "Method not allowed"),
    ],
)
def test_error_page_explains_status_and_returns_to_search(
    test_corpus_client, method, path, status, heading
):
    response = test_corpus_client.open(path, method=method)

    assert response.status_code == status
    html = response.get_data(as_text=True)
    assert f"<h1>{heading}</h1>" in html
    assert f"Error {status}" in html
    if status == 404:
        assert "We couldn’t find the page you requested. Check the address." in html
    else:
        assert "The method is not allowed for the requested URL." in html
    assert 'href="/"' in html.split("<main", 1)[1]
    assert "Back to search" in html
