"""previews module

This module handles the functionality to create and format the text previews
that are displayed for the search results.
"""

import re

from markupsafe import Markup, escape


def get_previews_for_page_id(page_ids, content_by_page_id, s_word, preview_length):
    """
    Generate preview texts for page IDs based on provided search term.

    This function generates preview texts from supplied OCR content, retaining
    the order of page_ids without accessing the database.
    The generated previews are centered around the search term with the
    specified preview length.
    The function employs a series of helper functions to create these previews,
    including text processing and formatting operations.

    Args:
        page_ids (iterable of int): Page IDs in display order.
        content_by_page_id (dict): OCR text keyed by page ID. Missing IDs use
        the existing unavailable-preview fallback.
        s_word (str): The term to generate preview text around.
        preview_length (int) : The length of the preview before and after the
        search term.

    Returns:
        previews_for_page_id (list): A list containing pairs of
        page IDs (int) and their corresponding preview texts (str).
    """

    previews_for_page_id = []

    for page_id in page_ids:
        content = content_by_page_id.get(page_id, "")
        content = replace_multiple_extra_white_spaces_with_just_one(content)

        match_spans = get_match_spans_for_highlighting_s_word(s_word, content)
        distinct_s_word_variants = get_distinct_s_word_variants(match_spans, content)

        preview_substrings_start_end_indexes = (
            get_all_start_and_end_indexes_for_preview_substrings(
                content,
                preview_length,
                match_spans,
            )
        )
        preview_substring_indexes = merge_overlapping_preview_substrings(
            preview_substrings_start_end_indexes
        )
        preview_string = get_preview_string(preview_substring_indexes, content)

        preview_string_with_highlighted_s_word = (
            add_html_tags_around_preview_string_parantheses(
                add_html_mark_tags_to_the_searched_term(
                    distinct_s_word_variants, preview_string
                )
            )
        )

        previews_for_page_id.append([page_id, preview_string_with_highlighted_s_word])

    return previews_for_page_id


def replace_multiple_extra_white_spaces_with_just_one(text=""):
    """
    Replace multiple consecutive whitespace characters with a single space.

    Args:
        text (str): The input text string. Default is empty string: "".

    Returns:
        replaced_text (str): The modified text string with multiple consecutive
        spaces replaced by a single space.
    """

    pattern = r"\s{2,}"
    replaced_text = re.sub(pattern, " ", text)

    return replaced_text


def convert_diacritics_to_basic_latin_characters(string_to_convert=""):
    """
    Convert diacritics in a string to basic Latin characters.

    Args:
        string_to_convert (str, optional): The input string containing
        diacritics. Defaults to an empty string.

    Returns:
        converted_string (str): The input string with Romanian and Hungarian
        diacritics replaced by basic Latin characters, or an empty string if no
        argument is provided or an argument of invalid type is given.
    """

    if not isinstance(string_to_convert, str):
        return ""

    convert_diacritics_to_basic_latin_characters_dict = {
        192: 65,  # À -> A
        193: 65,  # Á -> A
        194: 65,  # Â -> A
        195: 65,  # Ã -> A
        196: 65,  # Ä -> A
        197: 65,  # Å -> A
        258: 65,  # Ă -> A
        224: 97,  # à -> a
        225: 97,  # á -> a
        226: 97,  # â -> a
        227: 97,  # ã -> a
        228: 97,  # ä -> a
        259: 97,  # ă -> a
        200: 69,  # È -> E
        201: 69,  # É -> E
        202: 69,  # Ê -> E
        233: 101,  # é -> e
        234: 101,  # ê -> e
        232: 101,  # è -> e
        205: 73,  # Í -> I
        206: 73,  # Î -> I
        237: 105,  # í -> i
        238: 105,  # î -> i
        211: 79,  # Ó -> O
        213: 79,  # Õ -> O
        214: 79,  # Ö -> O
        336: 79,  # Ő -> O
        243: 111,  # ó -> o
        245: 111,  # õ -> o
        246: 111,  # ö -> o
        337: 111,  # ő -> o
        218: 85,  # Ú -> U
        220: 85,  # Ü -> U
        368: 85,  # Ű -> U
        250: 117,  # ú -> u
        252: 117,  # ü -> u
        369: 117,  # ű -> u
        350: 83,  # Ş -> S
        536: 83,  # Ș -> S
        351: 115,  # ş -> s
        537: 115,  # ș -> s
        538: 84,  # Ț -> T
        354: 84,  # Ţ -> T
        539: 116,  # ț -> t
        355: 116,  # ţ -> t
    }

    converted_string = string_to_convert.translate(
        convert_diacritics_to_basic_latin_characters_dict
    )

    return converted_string


def get_indexes_for_highlighting_s_word(s_word, content):
    """
    Find all starting indices of a specified term in the given content.

    Args:
        s_word (str): The term to search for.
        content (str): The text to search within.

    Returns:
        indexes_for_highlighting_s_word (list): A list of integers representing
        the starting indexes of each occurrence of the searched term.
    """

    return [
        start for start, _ in get_match_spans_for_highlighting_s_word(s_word, content)
    ]


def get_match_spans_for_highlighting_s_word(s_word, content):
    """Return source-text spans for non-overlapping normalized matches.

    Matching retains the existing diacritic translation and whole-string lower
    conversion. Lowercase expansions are mapped back to their source characters
    so both endpoints refer to content, rather than the normalized copy.
    """
    translated_content = convert_diacritics_to_basic_latin_characters(content)
    formatted_content_string = translated_content.lower()
    formatted_s_word = convert_diacritics_to_basic_latin_characters(s_word).lower()
    if not formatted_s_word:
        return []

    source_offsets = None
    if len(formatted_content_string) != len(translated_content):
        # Translation is one-to-one. Each expanded lowercase character keeps
        # the position of the source character that produced it. Use only the
        # lengths here: matching above retains contextual whole-string casing.
        source_offsets = [
            index
            for index, character in enumerate(translated_content)
            for _ in character.lower()
        ]

    match_spans = []
    normalized_start = formatted_content_string.find(formatted_s_word)
    while normalized_start != -1:
        normalized_end = normalized_start + len(formatted_s_word)
        if source_offsets is None:
            match_spans.append((normalized_start, normalized_end))
        else:
            match_spans.append(
                (
                    source_offsets[normalized_start],
                    source_offsets[normalized_end - 1] + 1,
                )
            )

        normalized_start = formatted_content_string.find(
            formatted_s_word, normalized_end
        )

    return match_spans


def get_distinct_s_word_variants(match_spans, content):
    """
    Find distinct versions of the searched term in the given content.

    The function returns variations caused by different case letters or the use
    of diacritics for a term (i, e.: "Darwin", "darwin" or "Babeș","Babes").

    Args:
        match_spans (list of tuple): Half-open match spans in content.
        content (str): The string in which to search for the term.

    Returns:
        distinct_s_words_variants (list of str): A list of distinct variants of
        the searched term.
    """

    distinct_s_word_variants = []

    for start, end in match_spans:
        string_to_search = content[start:end]
        if string_to_search not in distinct_s_word_variants:
            distinct_s_word_variants.append(string_to_search)

    return distinct_s_word_variants


def add_html_mark_tags_to_the_searched_term(distinct_s_word_variants, content):
    """
    Escape text and add HTML 'mark' tags around every variant of a term.

    Args:
        distinct_s_word_variants (list of str): A list of distinct variants for
        a term.
        content (str): The content string to modify.

    Returns:
        markupsafe.Markup: Escaped content with HTML 'mark' tags around each
        variant of the term.
    """

    content = str(content)
    if not distinct_s_word_variants:
        return escape(content)

    pattern = "|".join(re.escape(word) for word in distinct_s_word_variants)
    fragments = []
    previous_end = 0

    # Match plain text so generated tags and entities are never searched.
    for match in re.finditer(pattern, content):
        fragments.append(escape(content[previous_end : match.start()]))
        fragments.append(Markup("<mark>{}</mark>").format(match.group()))
        previous_end = match.end()

    fragments.append(escape(content[previous_end:]))
    return Markup("").join(fragments)


def add_html_tags_around_preview_string_parantheses(content):
    """
    Add HTML 'b' and 'i' tags around every occurrance of "[...]" in the content.

    Args:
        content (str or markupsafe.Markup): Plain text or escaped preview markup.

    Returns:
        markupsafe.Markup: Escaped content with HTML 'b' and 'i' tags around
        every occurrance of "[...]" in the content.
    """

    return escape(content).replace("[...]", Markup("<b><i>[...]</i></b>"))


def get_all_start_and_end_indexes_for_preview_substrings(
    content, preview_length, match_spans
):
    """
    Build bounded, half-open preview windows around source-text match spans.

    Note:
        Context extends to word boundaries using the existing isalnum rule,
        so long words can make a window exceed the requested context length.
        A leading separator is skipped only when it is outside the match.

    Args:
        content (str): The content string to process.
        preview_length (int): Non-negative context length on each side.
        match_spans (list of tuple): Valid, nonempty half-open spans in content.

    Returns:
        list: One [start, end] window per match, containing the complete match
        and satisfying 0 <= start < end <= len(content). No matches return [].
    """

    preview_substrings_start_end_indexes = []
    content_length = len(content)

    for match_start, match_end in match_spans:
        start = max(0, match_start - preview_length)
        while start > 0 and content[start].isalnum():
            start -= 1
        if start < match_start and not content[start].isalnum():
            start += 1

        end = min(content_length, match_end + preview_length)
        while end < content_length and content[end].isalnum():
            end += 1

        preview_substrings_start_end_indexes.append([start, end])

    return preview_substrings_start_end_indexes


def merge_overlapping_preview_substrings(preview_substrings_start_end_indexes):
    """
    Merge overlapping intervals in a list of start and end indexes pairs.

    This function accepts a list (preview_substrings_start_end_indexes)
    containing lists of start and end indexes pairs. It merges overlapping
    intervals within the lists and returns a list containing the merged start
    and end index pairs. If there are no overlapping intervals, the function
    returns a list with the original lists passed.

    Args:
        preview_substrings_start_end_indexes (list): A list containing lists of
        start and end indexes pairs.

    Returns:
        preview_substrings_indexes (list): A list containing merged lists of
        start and end indexes.
    """

    preview_substrings_indexes = []

    pointer = 0
    while pointer <= len(preview_substrings_start_end_indexes) - 1:
        new_start = preview_substrings_start_end_indexes[pointer][0]
        new_end = preview_substrings_start_end_indexes[pointer][1]

        if pointer < len(preview_substrings_start_end_indexes) - 1:
            while (
                preview_substrings_start_end_indexes[pointer + 1][0]
                <= preview_substrings_start_end_indexes[pointer][1]
            ):
                new_end = preview_substrings_start_end_indexes[pointer + 1][1]
                pointer += 1
                if pointer == len(preview_substrings_start_end_indexes) - 1:
                    break

        interval = [new_start, new_end]
        preview_substrings_indexes.append(interval)
        pointer += 1

    return preview_substrings_indexes


def get_preview_string(preview_substrings_indexes, content):
    """
    Create a concatenated string with substrings based on provided indexes and
    delimited by " [...] ".

    A leading "[...] " marks omitted text when the first window starts after
    index zero. A trailing " [...]" marks omitted text when the last window
    ends before the content ends. Window end indexes are exclusive.

    Args:
        preview_substrings_indexes (list): A list containg lists of start and
        end indexes pairs.
        content (str): The text to extract the substrings from.
    Returns:
        preview_string (str): A concatenated string of substrings delimited by
        " [...] ". If preview_substrings_indexes is an empty list,
        "preview not available" is returned.
    """

    content_length = len(content)
    preview_string = "preview not available"

    if preview_substrings_indexes:
        substrings = []

        for substring_indexes in preview_substrings_indexes:
            start_index, end_index = substring_indexes[0], substring_indexes[1]
            substring = content[start_index:end_index]
            substrings.append(substring)

        preview_string = " [...] ".join(substrings)

        if not (
            preview_substrings_indexes[0][0] == 0
            and preview_substrings_indexes[-1][1] >= content_length
        ):
            if (
                preview_substrings_indexes[0][0] == 0
                and preview_substrings_indexes[-1][1] < content_length
            ):
                preview_string = preview_string + " [...]"
            elif (
                preview_substrings_indexes[0][0] > 0
                and preview_substrings_indexes[-1][1] >= content_length
            ):
                preview_string = "[...] " + preview_string
            else:
                preview_string = "[...] " + preview_string + " [...]"

    return preview_string
