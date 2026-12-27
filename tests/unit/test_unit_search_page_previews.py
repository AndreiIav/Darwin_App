from itertools import product

import pytest
from markupsafe import Markup

from application.search_page.previews import (
    add_html_mark_tags_to_the_searched_term,
    add_html_tags_around_preview_string_parantheses,
    convert_diacritics_to_basic_latin_characters,
    get_all_start_and_end_indexes_for_preview_substrings,
    get_distinct_s_word_variants,
    get_indexes_for_highlighting_s_word,
    get_match_spans_for_highlighting_s_word,
    get_preview_string,
    get_previews_for_page_id,
    merge_overlapping_preview_substrings,
    replace_multiple_extra_white_spaces_with_just_one,
)


def test_previews_format_supplied_content_without_app_context_and_preserve_order():
    page_ids = [42, 7]
    # Mapping order deliberately differs from display order.
    content_by_page_id = {
        7: "Second BUCURESTI <b>OCR</b> & 'quoted' [...]",
        99: "Unrequested Bucuresti content",
        42: (
            "First București <script>alert(1)</script>"
            "<img src=x onerror='alert(1)'> &amp;"
        ),
    }

    previews = get_previews_for_page_id(
        page_ids, content_by_page_id, "bucuresti", preview_length=200
    )

    assert previews == [
        [
            42,
            "First <mark>București</mark> &lt;script&gt;alert(1)&lt;/script&gt;"
            "&lt;img src=x onerror=&#39;alert(1)&#39;&gt; &amp;amp;",
        ],
        [
            7,
            "Second <mark>BUCURESTI</mark> &lt;b&gt;OCR&lt;/b&gt; "
            "&amp; &#39;quoted&#39; <b><i>[...]</i></b>",
        ],
    ]
    assert all(isinstance(preview, Markup) for _, preview in previews)


@pytest.mark.parametrize(
    "content_by_page_id",
    [{}, {7: ""}, {7: "Unmatched OCR <img src=x>"}],
)
def test_previews_preserve_fallback_for_missing_empty_or_unmatched_content(
    content_by_page_id,
):
    previews = get_previews_for_page_id([7], content_by_page_id, "bucuresti", 200)

    assert previews == [[7, "preview not available"]]
    assert isinstance(previews[0][1], Markup)


def test_previews_for_no_page_ids_are_empty():
    assert get_previews_for_page_id([], {7: "Bucuresti"}, "bucuresti", 200) == []


# Tests for replace_multiple_extra_white_spaces_with_just_one
class TestReplaceMultipleExtraWhiteSpacesWithJustOne:
    def test_replace_multiple_extra_white_spaces_with_just_one_with_multiple_consecutive_spaces(
        self,
    ):
        text = "Charles  Darwin      was        a               great  scientist"

        assert (
            replace_multiple_extra_white_spaces_with_just_one(text)
            == "Charles Darwin was a great scientist"
        )

    def test_replace_multiple_extra_white_spaces_with_no_argument_passed(
        self,
    ):
        assert replace_multiple_extra_white_spaces_with_just_one() == ""


# Tests for convert_diacritics_to_basic_latin_characters
class TestConvertDiacriticsToBasicLatinCharacters:
    def test_convert_diacritics_to_basic_latin_characters_with_no_argument_passed(
        self,
    ):
        assert convert_diacritics_to_basic_latin_characters() == ""

    invalid_parameters = [1, False, 3.14]

    @pytest.mark.parametrize("invalid_parameters", invalid_parameters)
    def test_convert_diacritics_to_basic_latin_characters_with_invalid_parameters(
        self,
        invalid_parameters,
    ):
        assert convert_diacritics_to_basic_latin_characters(invalid_parameters) == ""

    diacritics_to_basic_characters = [
        ("À", "A"),
        ("Á", "A"),
        ("Â", "A"),
        ("Ã", "A"),
        ("Ä", "A"),
        ("Å", "A"),
        ("Ă", "A"),
        ("à", "a"),
        ("á", "a"),
        ("â", "a"),
        ("ã", "a"),
        ("ä", "a"),
        ("ă", "a"),
        ("È", "E"),
        ("É", "E"),
        ("Ê", "E"),
        ("é", "e"),
        ("ê", "e"),
        ("è", "e"),
        ("Í", "I"),
        ("Î", "I"),
        ("í", "i"),
        ("î", "i"),
        ("Ó", "O"),
        ("Õ", "O"),
        ("Ö", "O"),
        ("Ő", "O"),
        ("ó", "o"),
        ("õ", "o"),
        ("ö", "o"),
        ("ő", "o"),
        ("Ú", "U"),
        ("Ü", "U"),
        ("Ű", "U"),
        ("ú", "u"),
        ("ü", "u"),
        ("ű", "u"),
        ("Ş", "S"),
        ("Ș", "S"),
        ("ş", "s"),
        ("ș", "s"),
        ("Ț", "T"),
        ("Ţ", "T"),
        ("ț", "t"),
        ("ţ", "t"),
    ]

    @pytest.mark.parametrize(
        "diacritics, basic_character", diacritics_to_basic_characters
    )
    def test_convert_diacritics_to_basic_latin_characters_converts_all_romanian_and_hungarian_diacritics(
        self,
        diacritics,
        basic_character,
    ):
        assert (
            convert_diacritics_to_basic_latin_characters(diacritics) == basic_character
        )

    words_with_diacritics_to_words_without_diacritics = [
        ("árvíztűrő tükörfúrógép", "arvizturo tukorfurogep"),
        ("ÁRVÍZTŰRŐ TÜKÖRFÚRÓGÉP", "ARVIZTURO TUKORFUROGEP"),
        ("vânătoare bărbați pietriș", "vanatoare barbati pietris"),
        ("VÂNĂTOARE BĂRBAȚI PIETRIȘ", "VANATOARE BARBATI PIETRIS"),
    ]

    @pytest.mark.parametrize(
        "words_with_diacritics, words_without_diacritics",
        words_with_diacritics_to_words_without_diacritics,
    )
    def test_convert_diacritics_to_basic_latin_characters_with_words_with_diacritics(
        self,
        words_with_diacritics,
        words_without_diacritics,
    ):
        assert (
            convert_diacritics_to_basic_latin_characters(words_with_diacritics)
            == words_without_diacritics
        )


# Tests for get_indexes_for_highlighting_s_word
class TestGetIndexesForHighlightingSWord:
    def test_get_indexes_for_highlighting_s_word_with_a_single_letter(
        self,
    ):
        assert get_indexes_for_highlighting_s_word("a", "Ana are mere si banane") == [
            0,
            2,
            4,
            17,
            19,
        ]

    def test_get_indexes_for_highlighting_s_word_with_a_word_with_diacritics(
        self,
    ):
        s_word = "Mărţişor"
        content = (
            "cumpărând mărţişorul elaborat de Liga Apărării contra"
            + " Atacurilor Aeriene, preţul fiind de 10 lei bucata,"
            + " mărţişor ce-1 vinde cu ocazia zilei de 1 Martie 1935."
            + " Acest mărţişor, însă cu panglicuţă"
        )
        assert get_indexes_for_highlighting_s_word(s_word, content) == [10, 105, 165]


# Tests for Unicode match coordinates
@pytest.mark.parametrize(
    "s_word, content, expected_spans",
    [
        ("darwin", "Darwin darwin", [(0, 6), (7, 13)]),
        ("BABES", "Babeș Babes", [(0, 5), (6, 11)]),
        ("aaaa", "aaaaaa", [(0, 4)]),
        ("darwin", "İ darwin", [(2, 8)]),
        ("darwin", "İ DARWIN İ Darwin", [(2, 8), (11, 17)]),
        ("darwin", "İ" * 220 + " darwin", [(221, 227)]),
        ("İabc", "i\u0307abc end", [(0, 5)]),
        ("i\u0307abc", "İabc end", [(0, 4)]),
        ("İabc", "İabc and i\u0307abc", [(0, 4), (9, 14)]),
        ("İİ", "İİİİ", [(0, 2), (2, 4)]),
        ("i", "İ i İ", [(0, 1), (2, 3), (4, 5)]),
        ("ΟΣ", "İ ΟΣ", [(2, 4)]),
        ("sand", "ſand", []),
        ("strasse", "Straße", []),
        ("darwin", "", []),
        ("absent", "İ darwin", []),
    ],
)
def test_match_spans_use_source_coordinates_and_existing_normalization(
    s_word, content, expected_spans
):
    spans = get_match_spans_for_highlighting_s_word(s_word, content)

    assert spans == expected_spans
    assert all(0 <= start < end <= len(content) for start, end in spans)
    assert get_indexes_for_highlighting_s_word(s_word, content) == [
        start for start, _ in expected_spans
    ]


@pytest.mark.parametrize(
    "content, term, context, expected_preview",
    [
        ("İ darwin", "darwin", 200, "İ <mark>darwin</mark>"),
        ("İ    Darwin", "darwin", 200, "İ <mark>Darwin</mark>"),
        (
            "İabc and i\u0307abc tail",
            "İabc",
            200,
            "<mark>İabc</mark> and <mark>i\u0307abc</mark> tail",
        ),
        (
            "İ" * 220 + " darwin",
            "darwin",
            1,
            "<b><i>[...]</i></b> <mark>darwin</mark>",
        ),
        (
            "abci\u0307 tail",
            "abcİ",
            0,
            "<mark>abci\u0307</mark> <b><i>[...]</i></b>",
        ),
        (
            "İ darwin <script>bad</script>",
            "darwin",
            200,
            "İ <mark>darwin</mark> &lt;script&gt;bad&lt;/script&gt;",
        ),
    ],
)
def test_unicode_previews_use_complete_source_matches(
    content, term, context, expected_preview
):
    previews = get_previews_for_page_id([42], {42: content}, term, context)

    assert previews == [[42, expected_preview]]
    assert isinstance(previews[0][1], Markup)


def test_distinct_variants_use_each_source_span_length():
    content = "İabc and i\u0307abc and İabc"
    spans = get_match_spans_for_highlighting_s_word("İabc", content)

    assert get_distinct_s_word_variants(spans, content) == ["İabc", "i\u0307abc"]


# Tests for get_distinct_s_word_variants
class TestGetDistinctSWordsVariants:
    def test_get_distinct_s_word_variants_with_term_differing_in_letter_case(
        self,
    ):
        content = "Darwin darwin Darwin DARWIN"
        match_spans = [(0, 6), (7, 13), (14, 20), (21, 27)]

        assert get_distinct_s_word_variants(match_spans, content) == [
            "Darwin",
            "darwin",
            "DARWIN",
        ]

    def test_get_distinct_s_word_variants_with_term_differing_in_diacritics(
        self,
    ):
        content = "Babeș Babes Babeș Babes"
        match_spans = [(0, 5), (6, 11), (12, 17), (18, 23)]

        assert get_distinct_s_word_variants(match_spans, content) == ["Babeș", "Babes"]


# Tests for add_html_mark_tags_to_the_searched_term
class TestAddHtmlMarkTagsToTheSearchedTerm:
    def test_add_html_mark_tags_to_the_searched_term_with_a_single_variant(
        self,
    ):
        distinct_s_word_variants = ["Darwin"]
        content = "Charles Darwin was a great scientist"

        assert (
            add_html_mark_tags_to_the_searched_term(distinct_s_word_variants, content)
            == "Charles <mark>Darwin</mark> was a great scientist"
        )

    def test_add_html_mark_tags_to_the_searched_term_with_a_multiple_variants(
        self,
    ):
        distinct_s_word_variants = ["Babeș", "BABEȘ", "Babes"]
        content = "Different versions of Babeș name: Babeș, BABEȘ, Babes."

        assert (
            add_html_mark_tags_to_the_searched_term(distinct_s_word_variants, content)
            == "Different versions of <mark>Babeș</mark> name: <mark>Babeș</mark>, <mark>BABEȘ</mark>, <mark>Babes</mark>."
        )

    @pytest.mark.parametrize(
        "variants, content, expected",
        [
            pytest.param(
                ["Darwin"],
                '<script>alert(1)</script><img src=x onerror="alert(1)"> '
                "Darwin & 'quoted'",
                "&lt;script&gt;alert(1)&lt;/script&gt;"
                "&lt;img src=x onerror=&#34;alert(1)&#34;&gt; "
                "<mark>Darwin</mark> &amp; &#39;quoted&#39;",
                id="escape-surrounding-ocr",
            ),
            pytest.param(
                ["<Darwin>"],
                "before <Darwin> after",
                "before <mark>&lt;Darwin&gt;</mark> after",
                id="escape-highlighted-text",
            ),
            pytest.param(
                ["Darwin"],
                "Darwin &lt;b&gt; &amp; &#60;",
                "<mark>Darwin</mark> &amp;lt;b&amp;gt; &amp;amp; &amp;#60;",
                id="preserve-literal-entities",
            ),
            pytest.param(
                ["mark", "Mark", "MARK"],
                "mark Mark MARK",
                "<mark>mark</mark> <mark>Mark</mark> <mark>MARK</mark>",
                id="avoid-matching-generated-tags",
            ),
            pytest.param(
                ["amp;"],
                "& amp; &amp;",
                "&amp; <mark>amp;</mark> &amp;<mark>amp;</mark>",
                id="avoid-matching-generated-entities",
            ),
            pytest.param(
                ["D.rwin"],
                "D.rwin Darwin",
                "<mark>D.rwin</mark> Darwin",
                id="match-variants-literally",
            ),
            pytest.param(
                [],
                "<b>OCR</b> &amp;",
                "&lt;b&gt;OCR&lt;/b&gt; &amp;amp;",
                id="escape-without-variants",
            ),
            pytest.param(
                ["Darwin"],
                "<b>OCR</b> &amp;",
                "&lt;b&gt;OCR&lt;/b&gt; &amp;amp;",
                id="escape-without-matches",
            ),
        ],
    )
    def test_highlighting_escapes_ocr_and_preserves_formatting(
        self, variants, content, expected
    ):
        result = add_html_mark_tags_to_the_searched_term(variants, content)

        assert result == expected
        assert isinstance(result, Markup)


# Tests for get_all_start_and_end_indexes_for_preview_substrings
class TestGetAllStartAndEndIndexesForPreviewSubstrings:
    def test_get_all_start_and_end_indexes_for_preview_substrings_with_searched_term_at_index_0(
        self,
    ):
        content = "Darwin as an emi nent geologist, whose observations"
        preview_length = 10
        s_word_string_length = len("Darwin")
        indexes = [0]

        expected_result = [[0, 16]]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )

    def test_get_all_start_and_end_indexes_for_preview_substrings_with_searched_term_at_last_index(
        self,
    ):
        content = "Publication of his journal of the vo yage made Darwin"
        preview_length = 10
        s_word_string_lenth = len("Darwin")
        indexes = [47]

        expected_result = [[indexes[0] - preview_length, len(content)]]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_lenth) for index in indexes],
            )
            == expected_result
        )

    def test_get_all_start_and_end_indexes_for_preview_substrings_with_searched_term_in_the_middle(
        self,
    ):
        content = "Publication of his journal of the yage made Darwin famous as a popular author"
        preview_length = 10
        s_word_string_length = len("Darwin")
        indexes = [44]

        expected_result = [
            [
                indexes[0] - preview_length,
                indexes[0] + s_word_string_length + preview_length,
            ]
        ]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )

    def test_get_all_start_and_end_indexes_for_preview_substrings_with_preview_length_start_in_the_middle_of_word(
        self,
    ):
        content = "Publication of his journal of the voyage made Darwin famous as a popular author"
        preview_length = 10
        s_word_string_length = len("Darwin")
        indexes = [46]

        expected_result = [[34, indexes[0] + s_word_string_length + preview_length]]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )

    def test_get_all_start_and_end_indexes_for_preview_substrings_with_preview_length_end_in_the_middle_of_word(
        self,
    ):
        content = "Publication of his journal of the vo yage made Darwin famous popular author"
        preview_length = 10
        s_word_string_length = len("Darwin")
        indexes = [47]

        expected_result = [[indexes[0] - preview_length, 68]]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )

    def test_get_all_start_and_end_indexes_for_preview_substrings_with_multiple_indexes(
        self,
    ):
        content = (
            "Darwin as an eminent geologist, whose observations and Darwin theories"
            + " supported Charles Lyell's concept of Darwin gradual geological change. Publication"
            + " of his journal of the voyage made Darwin famous as a popular author"
        )
        preview_length = 10
        s_word_string_length = len("Darwin")
        indexes = [0, 55, 108, 188]

        expected_result = [[0, 20], [38, 80], [97, 133], [176, 204]]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )

    preview_lengths = [
        (5, [[0, 12], [51, 70], [97, 122], [183, 201]]),
        (15, [[0, 30], [38, 80], [89, 133], [172, 214]]),
        (25, [[0, 31], [31, 88], [81, 140], [161, 221]]),
        (100, [[0, 107], [0, 168], [7, 214], [89, 221]]),
        (200, [[0, 206], [0, 221], [0, 221], [0, 221]]),
    ]

    @pytest.mark.parametrize("preview_length, expected_result", preview_lengths)
    def test_get_all_start_and_end_indexes_for_preview_substrings_with_multiple_preview_length_values(
        self,
        preview_length,
        expected_result,
    ):
        content = (
            "Darwin as an eminent geologist, whose observations"
            + " and Darwin theories supported Charles Lyell's concept of Darwin gradual geological"
            + " change. Publication of his journal of the voyage made Darwin famous as a popular author"
        )
        s_word_string_length = len("Darwin")
        indexes = [0, 55, 108, 188]

        assert (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                [(index, index + s_word_string_length) for index in indexes],
            )
            == expected_result
        )


# Tests for bounded preview windows
@pytest.mark.parametrize(
    "content, term, context, expected_windows",
    [
        ("darwin " + "x" * 199, "darwin", 200, [[0, 206]]),
        ("darwin " + "x" * 203, "darwin", 200, [[0, 210]]),
        ("darwin abc", "darwin", 200, [[0, 10]]),
        ("darwin", "darwin", 0, [[0, 6]]),
        ("darwin", "darwin", 200, [[0, 6]]),
        ("alpha darwin", "darwin", 200, [[0, 12]]),
        ("darwinism rest", "darwin", 0, [[0, 9]]),
        ("abcdefghdarwin end", "darwin", 0, [[0, 14]]),
        (
            "x" * 250 + "darwin" + "x" * 10 + " darwin",
            "darwin",
            200,
            [[0, 273], [0, 273]],
        ),
        ("İ" * 220 + " darwin", "darwin", 200, [[0, 227]]),
        ("-darwin examples", "-darwin", 200, [[0, 16]]),
        ("prefix -darwin suffix", "-darwin", 0, [[7, 14]]),
        ("(darwin)", "darwin", 200, [[1, 8]]),
        ("!!darwin", "darwin", 200, [[1, 8]]),
        (" darwin ", "darwin", 200, [[1, 8]]),
        ("alpha darwin, omega.", "darwin", 1, [[6, 13]]),
        ("İ darwin", "darwin", 10000, [[0, 8]]),
        ("....", "....", 0, [[0, 4]]),
        ("", "darwin", 200, []),
        ("alpha", "darwin", 200, []),
    ],
)
def test_preview_windows_stay_in_bounds_and_contain_complete_matches(
    content, term, context, expected_windows
):
    spans = get_match_spans_for_highlighting_s_word(term, content)

    windows = get_all_start_and_end_indexes_for_preview_substrings(
        content, context, spans
    )

    assert windows == expected_windows
    assert len(windows) == len(spans)
    for (match_start, match_end), (start, end) in zip(spans, windows):
        assert 0 <= start <= match_start < match_end <= end <= len(content)


@pytest.mark.parametrize(
    "content, term, context, expected_preview",
    [
        (
            "darwin " + "x" * 199,
            "darwin",
            200,
            "<mark>darwin</mark> " + "x" * 199,
        ),
        (
            "darwin " + "x" * 203,
            "darwin",
            200,
            "<mark>darwin</mark> " + "x" * 203,
        ),
        (
            "x" * 250 + "darwin" + "x" * 10 + " darwin",
            "darwin",
            200,
            "x" * 250 + "<mark>darwin</mark>" + "x" * 10 + " <mark>darwin</mark>",
        ),
        (
            "İ" * 220 + " darwin",
            "darwin",
            200,
            "İ" * 220 + " <mark>darwin</mark>",
        ),
        ("-darwin examples", "-darwin", 200, "<mark>-darwin</mark> examples"),
        (
            "prefix -darwin suffix",
            "-darwin",
            0,
            "<b><i>[...]</i></b> <mark>-darwin</mark> <b><i>[...]</i></b>",
        ),
        ("darwin", "darwin", 0, "<mark>darwin</mark>"),
        (
            "(darwin)",
            "darwin",
            200,
            "<b><i>[...]</i></b> <mark>darwin</mark>)",
        ),
        (
            "alpha darwin, omega.",
            "darwin",
            1,
            "<b><i>[...]</i></b> <mark>darwin</mark>, <b><i>[...]</i></b>",
        ),
        (
            "darwin <script>bad</script>",
            "darwin",
            200,
            "<mark>darwin</mark> &lt;script&gt;bad&lt;/script&gt;",
        ),
    ],
)
def test_boundary_previews_retain_matches_words_and_omission_markers(
    content, term, context, expected_preview
):
    previews = get_previews_for_page_id([42], {42: content}, term, context)

    assert previews == [[42, expected_preview]]
    assert isinstance(previews[0][1], Markup)


@pytest.mark.parametrize("context", [0, 1, 2, 5, 200, 10000])
def test_generated_windows_preserve_all_matches_across_boundary_combinations(context):
    for prefix, middle, suffix in product(("", " ", ".", "abc", "longword"), repeat=3):
        content = replace_multiple_extra_white_spaces_with_just_one(
            prefix + "term" + middle + "term" + suffix
        )
        spans = get_match_spans_for_highlighting_s_word("term", content)
        assert len(spans) == 2
        windows = get_all_start_and_end_indexes_for_preview_substrings(
            content, context, spans
        )

        assert len(windows) == len(spans)
        for (match_start, match_end), (start, end) in zip(spans, windows):
            assert 0 <= start <= match_start < match_end <= end <= len(content)
        assert [end for _, end in windows] == sorted(end for _, end in windows)
        preview = get_previews_for_page_id([1], {1: content}, "term", context)[0][1]
        assert preview.count("<mark>term</mark>") == 2


# Tests for merge_overlapping_preview_substrings
class TestMergeOverlappingPreviewSubstrings:
    def test_merge_overlapping_preview_substrings_with_non_overlapping_indexes(
        self,
    ):
        preview_substrings_start_end_indexes = [[0, 12], [17, 28], [36, 80]]
        expected_result = [[0, 12], [17, 28], [36, 80]]

        assert (
            merge_overlapping_preview_substrings(preview_substrings_start_end_indexes)
            == expected_result
        )

    def test_merge_overlapping_preview_substrings_with_overlapping_indexes(
        self,
    ):
        preview_substrings_start_end_indexes = [
            [0, 18],
            [17, 28],
            [95, 100],
            [96, 102],
            [103, 110],
            [103, 111],
            [112, 116],
            [116, 120],
            [121, 126],
            [124, 129],
            [128, 131],
            [130, 133],
        ]
        expected_result = [[0, 28], [95, 102], [103, 111], [112, 120], [121, 133]]

        assert (
            merge_overlapping_preview_substrings(preview_substrings_start_end_indexes)
            == expected_result
        )

    def test_merge_overlapping_preview_substrings_with_overlapping_and_non_overlapping_indexes(
        self,
    ):
        preview_substrings_start_end_indexes = [
            [0, 18],
            [17, 28],
            [29, 35],
            [36, 40],
            [42, 45],
            [42, 46],
            [47, 70],
            [71, 80],
            [112, 116],
            [116, 120],
        ]

        expected_results = [
            [0, 28],
            [29, 35],
            [36, 40],
            [42, 46],
            [47, 70],
            [71, 80],
            [112, 120],
        ]

        assert (
            merge_overlapping_preview_substrings(preview_substrings_start_end_indexes)
            == expected_results
        )


# Tests for get_preview_string
class TestGetPreviewString:
    def test_get_preview_string_with_no_added_brackets_at_the_start_or_end_of_preview_string(
        self,
    ):
        preview_substring_indexes = [[0, 30], [38, 80], [89, 133]]
        content = (
            "Darwin as an eminent geologist, whose observations and Darwin theories"
            + " supported Charles Lyell's concept of Darwin gradual geological"
        )

        expected_result = (
            "Darwin as an eminent geologist [...] observations and Darwin theories"
            + " supported [...] Lyell's concept of Darwin gradual geological"
        )

        assert get_preview_string(preview_substring_indexes, content) == expected_result

    def test_get_preview_string_with_added_bracket_at_the_end_of_preview_string(
        self,
    ):
        preview_substring_indexes = [[0, 30], [38, 80], [89, 133]]
        content = (
            "Darwin as an eminent geologist, whose observations and Darwin theories"
            + " supported Charles Lyell's concept of Darwin gradual geological change."
        )

        expected_result = (
            "Darwin as an eminent geologist [...] observations and"
            + " Darwin theories supported [...] Lyell's concept of"
            + " Darwin gradual geological [...]"
        )

        assert get_preview_string(preview_substring_indexes, content) == expected_result

    def test_get_preview_string_with_added_bracket_at_the_start_of_preview_string(
        self,
    ):
        preview_substring_indexes = [[6, 55], [63, 105], [114, 158]]
        content = (
            "as an eminent geologist. Darwin as an eminent geologist, whose observations"
            + " and Darwin theories supported Charles Lyell's concept of Darwin gradual geological"
        )

        expected_result = (
            "[...] eminent geologist. Darwin as an eminent geologist [...]"
            + " observations and Darwin theories supported [...] Lyell's"
            + " concept of Darwin gradual geological"
        )

        assert get_preview_string(preview_substring_indexes, content) == expected_result

    def test_get_preview_string_with_added_brackets_at_the_start_and_end_of_preview_string(
        self,
    ):
        preview_substring_indexes = [[6, 55], [63, 105], [114, 158]]
        content = (
            "as an eminent geologist. Darwin as an eminent geologist, whose"
            + " observations and Darwin theories supported Charles Lyell's"
            + " concept of Darwin gradual geological change"
        )

        expected_result = (
            "[...] eminent geologist. Darwin as an eminent"
            + " geologist [...] observations and Darwin theories"
            + " supported [...] Lyell's concept of Darwin gradual"
            + " geological [...]"
        )

        assert get_preview_string(preview_substring_indexes, content) == expected_result

    def test_get_preview_string_with_empty_list_passed_for_preview_substring_indexes(
        self,
    ):
        preview_substring_indexes = []
        content = "Darwin as an eminent geologist, whose observations"

        expected_result = "preview not available"

        assert get_preview_string(preview_substring_indexes, content) == expected_result


# Tests for add_html_tags_around_preview_string_parantheses
class TestAddHtmlTagsAroundPreviewStringParantheses:
    def test_add_html_tags_around_preview_string_parantheses(self):
        content = "[...] abc[...]cbd [...] bnm[...] [...]"
        expected_result = "<b><i>[...]</i></b> abc<b><i>[...]</i></b>cbd <b><i>[...]</i></b> bnm<b><i>[...]</i></b> <b><i>[...]</i></b>"

        assert (
            add_html_tags_around_preview_string_parantheses(content) == expected_result
        )

    def test_omission_markers_escape_surrounding_ocr(self):
        content = "[...] <img src=x onerror='alert(1)'> &amp; [...]"
        expected = (
            "<b><i>[...]</i></b> "
            "&lt;img src=x onerror=&#39;alert(1)&#39;&gt; "
            "&amp;amp; <b><i>[...]</i></b>"
        )

        result = add_html_tags_around_preview_string_parantheses(content)

        assert result == expected
        assert isinstance(result, Markup)

    def test_omission_markers_preserve_escaped_highlighted_content(self):
        highlighted_content = add_html_mark_tags_to_the_searched_term(
            ["Darwin"], "[...] <Darwin> &amp; [...]"
        )
        expected = (
            "<b><i>[...]</i></b> &lt;<mark>Darwin</mark>&gt; "
            "&amp;amp; <b><i>[...]</i></b>"
        )

        result = add_html_tags_around_preview_string_parantheses(highlighted_content)

        assert result == expected
        assert isinstance(result, Markup)
