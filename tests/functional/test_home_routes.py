import pytest
from markupsafe import Markup


# Tests for "/" page
def test_get_home_page(test_corpus_client):
    response = test_corpus_client.get("/")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Search the magazine archive" in html
    assert 'placeholder="Enter a word or phrase"' in html
    assert "Use 4–200 characters. Diacritics are optional." in html
    assert "Magazines in the archive" in html
    assert html.index("/magazine_details?magazine_id=20") < html.index(
        "/magazine_details?magazine_id=10"
    )


def test_home_page_links_to_local_favicons(test_corpus_client):
    html = test_corpus_client.get("/").get_data(as_text=True)
    for path in ("/static/favicon.svg", "/static/favicon.ico"):
        assert f'rel="icon" href="{path}"' in html
        icon = test_corpus_client.get(path)
        assert icon.status_code == 200
        assert icon.mimetype.startswith("image/")
        assert icon.data


# Tests for "/magazine_details" page
@pytest.mark.parametrize(
    "magazine_id, expected_name, expected_rows",
    [(20, "Atlas", ["1930 2 3", "1931 1 1"]), (10, "Orion", ["1930 1 1"])],
)
def test_get_magazine_details_page(
    test_corpus_client, magazine_id, expected_name, expected_rows
):
    response = test_corpus_client.get(
        "/magazine_details", query_string={"magazine_id": magazine_id}
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert expected_name in html
    rows = [
        Markup(row.split("</tr>", 1)[0]).striptags() for row in html.split("<tr>")[1:]
    ]
    assert rows == ["Year Issues Pages", *expected_rows]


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
    html = response.get_data(as_text=True)
    assert "About the archive" in html
    assert "Capitalization and diacritics are optional." in html
    assert 'href="https://documente.bcucluj.ro/periodice.html"' in html
    assert "Central University Library of Cluj-Napoca" in html
    assert "Filter by magazine" in html
    assert "Open PDF" in html
    assert "User data" in html
