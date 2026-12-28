from flask import Blueprint, current_app, render_template, request, session

from application.search_page.helpers import format_search_word, store_s_word_in_session
from application.search_page.search_service import get_search_results

# Blueprint configuration
search_page_bp = Blueprint(
    "search_page_bp",
    __name__,
    template_folder="templates",
    static_folder="static",
    url_prefix="/results",
)

"""
Blueprint: search_page_bp
This blueprint handles the display of the search results.
"""


@search_page_bp.route("/search", methods=["GET"])
def search_for_term():
    session_s_word = session.get("s_word")
    request_s_word = request.args.get("search_box")

    current_app.logger.info(
        "Calling the search_for_term() function with search_box"
        f" parameter: {request.args.get('search_box')}"
    )

    # Only an omitted parameter can resume the previous search.
    s_word = session_s_word if request_s_word is None else request_s_word
    if not isinstance(s_word, str):
        current_app.logger.info(
            "Displaying no_results_found page: no valid search input"
        )
        return render_template("no_results_found.html", not_minimum_s_word_length=True)

    accepted_special_characters = current_app.config["ACCEPTED_FTS5_SPECIAL_CHARACTERS"]
    s_word = format_search_word(
        s_word, accepted_special_characters=accepted_special_characters
    )

    current_app.logger.info(f"Formatted search term to: {s_word}")

    if len(s_word) < 4 or len(s_word) > 200:
        current_app.logger.info(
            f"Displaying no_results_found page because s_word length is: {len(s_word)}"
        )
        return render_template("no_results_found.html", not_minimum_s_word_length=True)

    s_word = store_s_word_in_session(session_s_word, s_word)

    page = request.args.get("page", 1, type=int)

    current_app.logger.info(f"Displaying /search page: {page}")

    magazine_filter = request.args.get("magazine_filter")
    search_data = get_search_results(s_word, page, magazine_filter)
    if search_data is None:
        current_app.logger.info(
            f"Displaying no_results_found page because s_word was not found: {s_word}"
        )
        return render_template("no_results_found.html", searched_term=s_word)

    return render_template(
        "search_page.html",
        searched_term=s_word,
        magazine_filter=magazine_filter,
        **search_data,
    )
