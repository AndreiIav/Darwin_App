import pytest
from markupsafe import Markup

from application.search_page.previews import get_previews_for_page_id
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    paginate_results,
)


# Tests for get_previews_for_page_id
class TestGetPreviewsForPageId:
    def test_get_previews_for_page_id_length_of_response_is_correct(
        self, test_client, set_up_data_for_previews_for_page_id
    ):
        s_word, paginated_details_for_searched_term = (
            set_up_data_for_previews_for_page_id[0],
            set_up_data_for_previews_for_page_id[2],
        )

        res = get_previews_for_page_id(
            paginated_details_for_searched_term, s_word=s_word, preview_length=100
        )

        assert len(res) == 1

    def test_get_previews_for_page_id_response_type_is_correct(
        self, test_client, set_up_data_for_previews_for_page_id
    ):
        s_word, paginated_details_for_searched_term = (
            set_up_data_for_previews_for_page_id[0],
            set_up_data_for_previews_for_page_id[2],
        )

        res = get_previews_for_page_id(
            paginated_details_for_searched_term, s_word=s_word, preview_length=100
        )

        assert isinstance(res, list)
        assert isinstance(res[0][0], int)
        assert isinstance(res[0][1], str)

    def test_get_previews_for_page_id_response_content_is_correct(
        self, test_client, set_up_data_for_previews_for_page_id
    ):
        (
            s_word,
            page_id,
            paginated_details_for_searched_term,
        ) = set_up_data_for_previews_for_page_id

        expected_page_id = page_id
        expected_preview_text = (
            "<b><i>[...]</i></b> Cojocariu proprietariu. D. <mark>Andrei Mocioni</mark>"
            + " „ Paulu Vasiciu. oons <b><i>[...]</i></b>"
        )

        res = get_previews_for_page_id(
            paginated_details_for_searched_term, s_word=s_word, preview_length=20
        )

        print(res[0][1])

        assert res[0][0] == expected_page_id
        assert res[0][1] == expected_preview_text

    def test_get_previews_for_page_id_escapes_ocr_and_preserves_page_ids(
        self, test_client, monkeypatch
    ):
        results = paginate_results(
            get_details_for_searched_term("bucuresti"),
            page=1,
            per_page=2,
            error_out=True,
        )
        page_ids = [result[-1] for result in results]
        assert len(page_ids) == 2

        content_by_page_id = {
            page_ids[0]: (
                "First București <script>alert(1)</script>"
                "<img src=x onerror='alert(1)'> &amp;"
            ),
            page_ids[1]: "Second BUCURESTI <b>OCR</b> & 'quoted' [...]",
        }

        def fake_get_content(page_id):
            return content_by_page_id[page_id]

        monkeypatch.setattr(
            "application.search_page.previews.get_magazine_content_details",
            fake_get_content,
        )

        res = get_previews_for_page_id(results, "bucuresti", preview_length=200)

        assert res == [
            [
                page_ids[0],
                "First <mark>București</mark> &lt;script&gt;alert(1)&lt;/script&gt;"
                "&lt;img src=x onerror=&#39;alert(1)&#39;&gt; &amp;amp;",
            ],
            [
                page_ids[1],
                "Second <mark>BUCURESTI</mark> &lt;b&gt;OCR&lt;/b&gt; "
                "&amp; &#39;quoted&#39; <b><i>[...]</i></b>",
            ],
        ]
        assert all(isinstance(preview, Markup) for page_id, preview in res)

    @pytest.mark.parametrize("content", ["", "Unmatched OCR <img src=x>"])
    def test_get_previews_for_page_id_preserves_fallback(
        self, test_client, set_up_data_for_previews_for_page_id, monkeypatch, content
    ):
        s_word, page_id, results = set_up_data_for_previews_for_page_id
        monkeypatch.setattr(
            "application.search_page.previews.get_magazine_content_details",
            lambda page_id: content,
        )

        res = get_previews_for_page_id(results, s_word, preview_length=200)

        assert res == [[page_id, "preview not available"]]
        assert isinstance(res[0][1], Markup)
