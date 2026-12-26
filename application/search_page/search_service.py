"""Coordinate validated searches without reading HTTP requests or rendering pages."""

from flask import current_app

from application import cache
from application.search_page.helpers import format_search_word
from application.search_page.previews import get_previews_for_page_id
from application.search_page.search_page_data_repository import (
    get_details_for_searched_term,
    get_details_for_searched_term_for_specific_magazine,
    get_distinct_magazine_names_and_count_for_searched_term,
    get_magazine_content_details_for_page_ids,
    paginate_results,
)


def get_search_results(s_word, page, magazine_filter=None):
    """Return search data, or None for an unfiltered search with no matches.

    The caller supplies a normalized, validated term. An application context is
    required for configuration, cache and database access; no request is needed.
    Filtered empty searches retain pagination and an empty preview list.
    """
    formatted_s_word = format_search_word(
        s_word,
        separator="+",
        accepted_special_characters=current_app.config[
            "ACCEPTED_FTS5_SPECIAL_CHARACTERS"
        ],
    )
    current_app.logger.info(f"Formatted s_word to: {formatted_s_word}")
    details_for_searched_term = get_details_for_searched_term(formatted_s_word)

    summary_cache_key = f"search_counts:v1:{formatted_s_word}"
    summary = cache.get(summary_cache_key)
    if summary is None:
        summary = list(
            get_distinct_magazine_names_and_count_for_searched_term(
                details_for_searched_term
            )
        )
        cache.set(summary_cache_key, summary)

    counts_by_magazine = dict(summary)
    if not magazine_filter:
        total = sum(counts_by_magazine.values())
        if total == 0:
            return None
    else:
        current_app.logger.info(f"magazine_filter set to: {magazine_filter}")
        details_for_searched_term = get_details_for_searched_term_for_specific_magazine(
            details_for_searched_term, magazine_filter
        )
        total = counts_by_magazine.get(magazine_filter, 0)

    results = paginate_results(
        details_for_searched_term,
        page,
        per_page=current_app.config["RESULTS_PER_PAGE"],
        error_out=current_app.config["ERROR_OUT"],
        total=total,
    )
    page_ids = [result[-1] for result in results]
    content_by_page_id = get_magazine_content_details_for_page_ids(page_ids)
    previews = get_previews_for_page_id(
        page_ids,
        content_by_page_id,
        s_word,
        current_app.config["PREVIEW_SUBSTRING_LENGTH"],
    )

    return {
        "details_for_searched_term": results,
        "details_for_searched_term_length": total,
        "distinct_magazines_and_count": summary,
        "previews": previews,
    }
