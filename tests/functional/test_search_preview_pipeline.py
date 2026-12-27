"""Exercise preview boundaries through real FTS, orchestration and HTML rendering."""

import re

import pytest

from application import db

OMISSION = "<b><i>[...]</i></b>"


def insert_pages(pages):
    """Keep OCR rows and the contentless FTS index in sync in the test corpus."""
    with db.engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content VALUES (?, ?, ?, ?)", pages
        )
        conn.exec_driver_sql(
            "INSERT INTO magazine_number_content_fts(rowid, magazine_content) VALUES (?, ?)",
            [(page_id, content) for page_id, _, content, _ in pages],
        )


def rendered_previews(response):
    return [
        preview.strip()
        for preview in re.findall(
            r'<div data-testid="preview_content"[^>]*>(.*?)</div>',
            response.get_data(as_text=True),
            flags=re.DOTALL,
        )
    ]


@pytest.mark.parametrize(
    "content, term, context, expected",
    [
        pytest.param(
            "darwin " + "x" * 199,
            "darwin",
            200,
            "<mark>darwin</mark> " + "x" * 199,
            id="right-bound-equals-page-length",
        ),
        pytest.param(
            "darwin " + "x" * 203,
            "darwin",
            200,
            "<mark>darwin</mark> " + "x" * 203,
            id="right-bound-extends-through-final-ocr-word",
        ),
        pytest.param(
            "x" * 250 + "darwin" + "x" * 10 + " darwin",
            "darwin",
            200,
            "x" * 250 + "<mark>darwin</mark>" + "x" * 10 + " <mark>darwin</mark>",
            id="left-bound-extends-through-long-ocr-word",
        ),
        pytest.param(
            "İ" * 220 + " darwin",
            "darwin",
            200,
            "İ" * 220 + " <mark>darwin</mark>",
            id="unicode-expansion-before-match",
        ),
        pytest.param(
            "abci\u0307 tail",
            "abcİ",
            0,
            "<mark>abci\u0307</mark> " + OMISSION,
            id="expanded-match-end-with-zero-context",
        ),
        pytest.param(
            "darwin", "darwin", 0, "<mark>darwin</mark>", id="zero-context-at-page-end"
        ),
        pytest.param(
            "darwin <script>bad</script>" + "x" * 180,
            "darwin",
            200,
            "<mark>darwin</mark> &lt;script&gt;bad&lt;/script&gt;" + "x" * 180,
            id="right-bound-with-escaped-ocr",
        ),
        pytest.param(
            "-darwin", "-darwin", 200, "<mark>-darwin</mark>", id="searched-punctuation"
        ),
        pytest.param(
            "(darwin)",
            "darwin",
            200,
            OMISSION + " <mark>darwin</mark>)",
            id="legacy-leading-punctuation",
        ),
        pytest.param(
            "one two three Darwin and Darwin then four five.",
            "darwin",
            10,
            OMISSION
            + " two three <mark>Darwin</mark> and <mark>Darwin</mark> then four "
            + OMISSION,
            id="compatible-overlapping-windows",
        ),
        pytest.param(
            "Opening words Andrei Mocioni spoke today; ANDREI MOCIONI replied later.",
            "andrei mocioni",
            8,
            "Opening words <mark>Andrei Mocioni</mark> spoke today; "
            "<mark>ANDREI MOCIONI</mark> replied " + OMISSION,
            id="compatible-multiword-case-variants",
        ),
        pytest.param(
            "Earlier news about Babeș and BABES reached readers.",
            "babes",
            5,
            OMISSION
            + " about <mark>Babeș</mark> and <mark>BABES</mark> reached "
            + OMISSION,
            id="compatible-diacritic-variants",
        ),
        pytest.param(
            "Darwin <b>OCR</b> & literal [...] remains.",
            "darwin",
            200,
            "<mark>Darwin</mark> &lt;b&gt;OCR&lt;/b&gt; &amp; literal "
            + OMISSION
            + " remains.",
            id="compatible-html-and-omission-markers",
        ),
        pytest.param(
            "darwin\n\t  wrote   here",
            "darwin",
            200,
            "<mark>darwin</mark> wrote here",
            id="compatible-whitespace-normalization",
        ),
    ],
)
def test_complete_preview_pipeline(
    search_counts_client,
    search_sql_statements,
    monkeypatch,
    content,
    term,
    context,
    expected,
):
    monkeypatch.setitem(
        search_counts_client.application.config, "PREVIEW_SUBSTRING_LENGTH", context
    )
    insert_pages([(100, 1, content, 2)])

    # Repeat via the session fallback to cover both summary-cache paths.
    for request_number, query in enumerate([{"search_box": term}, {}]):
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)

        assert response.status_code == 200
        assert rendered_previews(response) == [expected]
        assert response.data.count(b'data-testid="result"') == 1
        assert b"<script>bad</script>" not in response.data
        assert len(search_sql_statements) == (3 if request_number == 0 else 2)


def test_mixed_boundary_previews_keep_page_and_magazine_associations(
    search_counts_client, search_sql_statements, monkeypatch
):
    monkeypatch.setitem(search_counts_client.application.config, "RESULTS_PER_PAGE", 2)
    insert_pages(
        [
            (100, 1, "darwin " + "x" * 199, 1),
            (101, 3, "İ" * 220 + " darwin", 2),
            (102, 4, "darwin <script>bad</script>", 1),
            (103, 5, "x" * 250 + "darwin" + "x" * 10 + " darwin", 2),
            (104, 2, "(darwin)", 1),
        ]
    )
    expected_by_id = {
        100: "<mark>darwin</mark> " + "x" * 199,
        101: "İ" * 220 + " <mark>darwin</mark>",
        102: "<mark>darwin</mark> &lt;script&gt;bad&lt;/script&gt;",
        103: "x" * 250 + "<mark>darwin</mark>" + "x" * 10 + " <mark>darwin</mark>",
        104: OMISSION + " <mark>darwin</mark>)",
    }
    cases = [
        ({"search_box": "darwin"}, [100, 101], 5),
        ({"page": 2}, [102, 103], 5),
        ({"page": 3}, [104], 5),
        ({"magazine_filter": "Zulu"}, [101, 103], 4),
        ({"magazine_filter": "Zulu", "page": 2}, [104, 100], 4),
        ({"magazine_filter": "Alpha"}, [102], 1),
        ({}, [100, 101], 5),
    ]
    for request_number, (query, expected_ids, total) in enumerate(cases):
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)

        assert response.status_code == 200
        assert rendered_previews(response) == [
            expected_by_id[page_id] for page_id in expected_ids
        ]
        assert f'<span class="fw-bold">{total}</span>' in response.get_data(
            as_text=True
        )
        assert len(search_sql_statements) == (3 if request_number == 0 else 2)

    for query in [{"page": 4}, {"magazine_filter": "Zulu", "page": 3}]:
        search_sql_statements.clear()
        response = search_counts_client.get("/results/search", query_string=query)

        assert response.status_code == 404
        assert not rendered_previews(response)
        assert len(search_sql_statements) == 1
