import pytest


# Tests for /results/
def test_get_results_page(test_client):
    s_word = "Bucuresti"
    response = test_client.get("/results/search", query_string={"search_box": s_word})

    assert response.status_code == 200
    assert b"Go back to home page" in response.data
    assert b"Number of results displayed by magazine name" in response.data


def test_post_results_page(test_client):
    s_word = "Victor+Babeș"
    response = test_client.post("/results/search", query_string={"search_box": s_word})

    assert response.status_code == 405


page = [2, 10, 22]


@pytest.mark.parametrize("page", page)
def test_get_results_page_pagination_existent_page(test_client, page):
    s_word = "Bucuresti"
    response = test_client.get(
        "/results/search",
        query_string={"search_box": s_word, "page": page},
    )

    assert response.status_code == 200
    assert b"Go back to home page" in response.data
    assert b"Number of results displayed by magazine name" in response.data


def test_get_results_page_pagination_not_existent_page(test_client):
    s_word = "Bucuresti"
    response = test_client.get(
        "/results/search", query_string={"search_box": s_word, "page": 23}
    )

    assert response.status_code == 404


def test_get_results_page_with_magazine_filter_first_page(test_client):
    s_word = "Bucuresti"
    magazine_filter = "Albina (1866-1876)"

    response = test_client.get(
        "/results/search",
        query_string={"magazine_filter": magazine_filter, "search_box": s_word},
    )

    assert response.status_code == 200
    assert b"Go back to home page" in response.data
    assert b"Go back to all results" in response.data


page = [2, 3]


@pytest.mark.parametrize("page", page)
def test_get_results_page_with_magazine_filter_pagination_existent_page(
    test_client, page
):
    s_word = "Bucuresti"
    magazine_filter = "Albina (1866-1876)"

    response = test_client.get(
        "/results/search",
        query_string={
            "magazine_filter": magazine_filter,
            "search_box": s_word,
            "page": page,
        },
    )

    assert response.status_code == 200
    assert b"Go back to home page" in response.data
    assert b"Go back to all results" in response.data


def test_get_results_page_with_magazine_filter_pagination_not_existent_page(
    test_client,
):
    s_word = "Bucuresti"
    magazine_filter = "Albina (1866-1876)"
    page = 4

    response = test_client.get(
        "/results/search",
        query_string={
            "magazine_filter": magazine_filter,
            "search_box": s_word,
            "page": page,
        },
    )

    assert response.status_code == 404


def test_get_results_page_with_accepted_special_characters(test_client):
    s_word = "-_.,„!?;:'"
    response = test_client.get("/results/search", query_string={"search_box": s_word})

    assert response.status_code == 200
    assert b"No results were found for" in response.data


def test_get_results_page_with_unaccepted_special_characters(test_client):
    s_word = r"()&/\|~{}[]+=<>"

    response = test_client.get("/results/search", query_string={"search_box": s_word})

    assert response.status_code == 200
    assert (
        b"The search term can have at least 4 characters and at most 200."
        in response.data
    )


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
    test_client, monkeypatch, content, expected_preview
):
    monkeypatch.setitem(test_client.application.config, "RESULTS_PER_PAGE", 2)
    monkeypatch.setattr(
        "application.search_page.previews.get_magazine_content_details",
        lambda page_id: content,
    )

    response = test_client.get(
        "/results/search", query_string={"search_box": "bucuresti"}
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert html.count('data-testid="preview_content"') == 2
    assert html.count(expected_preview) == 2
    assert "<img" not in html
    assert "<script>alert(1)</script>" not in html
