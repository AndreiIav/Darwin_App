import pytest

from application import db
from application.search_page import search_service


def content_queries(statements):
    return [
        statement
        for statement in statements
        if "magazine_number_content.magazine_content" in statement
    ]


@pytest.mark.parametrize(
    "per_page, magazine_filter, page, expected_ids",
    [
        (1, None, 1, [10]),
        (3, None, 2, [40, 50, 60]),
        (9, None, 1, [10, 20, 30, 40, 50, 60, 70, 80, 90]),
        (3, "Zulu", 1, [20, 70, 80]),
        (3, "Zulu", 2, [90, 30, 50]),
        (3, "Alpha", 1, [60]),
    ],
)
def test_search_loads_only_displayed_preview_content_with_constant_query_count(
    search_counts_client,
    search_sql_statements,
    monkeypatch,
    per_page,
    magazine_filter,
    page,
    expected_ids,
):
    monkeypatch.setitem(
        search_counts_client.application.config, "RESULTS_PER_PAGE", per_page
    )
    with db.engine.begin() as conn:
        conn.exec_driver_sql(
            "UPDATE magazine_number_content SET magazine_content = ? WHERE id = ?",
            [
                (f"Page {page_id} Bucuresti <b>OCR</b>", page_id)
                for page_id in range(10, 100, 10)
            ],
        )

    requested_ids = []
    original_lookup = search_service.get_magazine_content_details_for_page_ids

    def record_lookup(page_ids):
        requested_ids.append(list(page_ids))
        return original_lookup(page_ids)

    monkeypatch.setattr(
        search_service, "get_magazine_content_details_for_page_ids", record_lookup
    )
    query = {"search_box": "bucuresti", "page": page}
    if magazine_filter:
        query["magazine_filter"] = magazine_filter

    for request_number in range(2):
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)

        assert response.status_code == 200
        assert requested_ids[-1] == expected_ids
        assert len(requested_ids) == request_number + 1
        assert len(content_queries(search_sql_statements)) == 1
        assert len(search_sql_statements) == (3 if request_number == 0 else 2)
        html = response.get_data(as_text=True)
        assert html.count('data-testid="preview_content"') == len(expected_ids)
        positions = [
            html.index(f"Page {page_id} <mark>Bucuresti</mark> &lt;b&gt;OCR&lt;/b&gt;")
            for page_id in expected_ids
        ]
        assert positions == sorted(positions)


@pytest.mark.parametrize(
    "query, expected_status",
    [
        ({"search_box": "absent"}, 200),
        ({"search_box": "bucuresti", "magazine_filter": "Unknown"}, 200),
        ({"search_box": "bucuresti", "page": 4}, 404),
    ],
)
def test_empty_results_and_page_errors_do_not_read_preview_content(
    search_counts_client, search_sql_statements, query, expected_status
):
    response = search_counts_client.get("/results/search", query_string=query)

    assert response.status_code == expected_status
    assert not content_queries(search_sql_statements)


def test_missing_content_uses_fallback_on_the_matching_result_only(
    search_counts_client, monkeypatch
):
    original_lookup = search_service.get_magazine_content_details_for_page_ids

    def omit_one_page(page_ids):
        content = original_lookup(page_ids)
        del content[page_ids[1]]
        return content

    monkeypatch.setattr(
        search_service, "get_magazine_content_details_for_page_ids", omit_one_page
    )
    response = search_counts_client.get(
        "/results/search",
        query_string={"search_box": "bucuresti", "magazine_filter": "Zulu"},
    )

    assert response.status_code == 200
    result_blocks = response.data.split(b'<div data-testid="result"')[1:]
    assert len(result_blocks) == 3
    assert b"preview not available" not in result_blocks[0]
    assert b"preview not available" in result_blocks[1]
    assert b"preview not available" not in result_blocks[2]
    assert response.data.count(b"<mark>bucuresti</mark>") == 2


@pytest.mark.parametrize(
    "content, term, expected_preview",
    [
        (
            "İ darwin <script>bad</script>",
            "darwin",
            "İ <mark>darwin</mark> &lt;script&gt;bad&lt;/script&gt;",
        ),
        (
            "İabc and i\u0307abc <b>OCR</b>",
            "İabc",
            "<mark>İabc</mark> and <mark>i\u0307abc</mark> &lt;b&gt;OCR&lt;/b&gt;",
        ),
    ],
)
def test_rendered_unicode_previews_keep_source_positions_and_query_counts(
    search_counts_client, search_sql_statements, content, term, expected_preview
):
    with db.engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content VALUES (100, 1, ?, 2)", (content,)
        )
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content_fts(rowid, magazine_content) VALUES (100, ?)",
            (content,),
        )

    for request_number in range(2):
        search_sql_statements.clear()
        response = search_counts_client.get(
            "/results/search", query_string={"search_box": term}
        )

        assert response.status_code == 200
        assert response.data.count(b'data-testid="preview_content"') == 1
        html = response.get_data(as_text=True)
        assert expected_preview in html
        assert "<script>bad</script>" not in html
        assert len(search_sql_statements) == (3 if request_number == 0 else 2)
