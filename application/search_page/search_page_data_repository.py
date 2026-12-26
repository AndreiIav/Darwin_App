"""search_page_data_repository module

This module contains functions that extract data from database.
"""

from sqlalchemy import func

from application.models import (
    MagazineNumber,
    MagazineNumberContent,
    MagazineNumberContentFTS,
    Magazines,
    MagazineYear,
    db,
)


def get_details_for_searched_term(formatted_s_word):
    """
    Retrieve specific columns from multiple tables based on a provided search
    term.

    Args:
        formatted_s_word (str): The search term used for retrieval.

    Returns:
        all_details_for_searched_term (flask_sqlalchemy.query.Query): A Query
        object containing the retrieved results.

    This function returns a SQLAlchemy Query object that retrieves specific
    columns (Magazines.name, MagazineYear.year, MagazineNumber.magazine_number,
    MagazineNumberContent.magazine_page, MagazineNumber.magazine_number_link,
    and MagazineNumberContent.id) from multiple tables based on a provided
    search term.
    The search is performed on an FTS5 table, which enables fast text search
    capabilities.
    The Query object can be iterated to access the results in ascending page-ID
    order.
    """

    expression_to_search = '"' + formatted_s_word + '"' + "*"

    all_details_for_searched_term = (
        db.session.query(
            Magazines.name,
            MagazineYear.year,
            MagazineNumber.magazine_number,
            MagazineNumberContent.magazine_page,
            MagazineNumber.magazine_number_link,
            MagazineNumberContent.id,
        )
        .join(MagazineYear, Magazines.id == MagazineYear.magazine_id)
        .join(MagazineNumber, MagazineYear.id == MagazineNumber.magazine_year_id)
        .join(
            MagazineNumberContent,
            MagazineNumber.id == MagazineNumberContent.magazine_number_id,
        )
        .join(
            MagazineNumberContentFTS,
            MagazineNumberContent.id == MagazineNumberContentFTS.rowid,
        )
        .filter(MagazineNumberContentFTS.magazine_content.match(expression_to_search))
        .order_by(MagazineNumberContent.id)
    )

    return all_details_for_searched_term


def get_details_for_searched_term_for_specific_magazine(
    details_for_searched_term, magazine_filter
):
    """
    Filter a SQLAlchemy Query object based on a provided filter term.

    Args:
        details_for_searched_term (flask_sqlalchemy.query.Query): The Query
        object returned by the get_details_for_searched_term function.
        magazine_filter (str): The filter term representing Magazines.name.

    Returns:
        details_for_specific_magazine (flask_sqlalchemy.query.Query): A new
        Query object containing results ordered by year, issue, page and page ID.
    """

    details_for_specific_magazine = (
        details_for_searched_term.filter(Magazines.name == magazine_filter)
        .order_by(None)
        .order_by(
            MagazineYear.year,
            MagazineNumber.magazine_number,
            MagazineNumberContent.magazine_page,
            MagazineNumberContent.id,
        )
    )

    return details_for_specific_magazine


def paginate_results(
    details_for_searched_term, page, per_page, error_out, *, total=None
):
    """
    Generate a SQLAlchemy Pagination object for the provided Query.

    Args:
        details_for_searched_term (flask_sqlalchemy.query.Query): The SQLAlchemy
        Query object to paginate.
        page (int): The page number to retrieve.
        per_page (int): The number of results to be displayed on a page.
        error_out (bool): The error flag for the error_out argument for the
        pagination object.
        total (int or None): A known total to reuse without a count query.
        If omitted, pagination calculates the total as before.

    Returns:
        flask_sqlalchemy.pagination.QueryPagination: A Pagination object
        representing the subset of query results for the requested page.
    """
    results = details_for_searched_term.paginate(
        page=page, per_page=per_page, error_out=error_out, count=total is None
    )
    if total is not None:
        results.total = total
    return results


def get_distinct_magazine_names_and_count_for_searched_term(details_for_searched_term):
    """
    Retrieve distinct magazine names and search term counts.

    Args:
        details_for_searched_term (flask_sqlalchemy.query.Query): A Query object
        containing all search results for a specific term.

    Returns:
        distinct_magazine_names_and_count_for_searched_term
        (flask_sqlalchemy.query.Query): A Query object containing tuples of
        magazine names and search term counts.

    The Query object can be iterated to access the magazine names and their
    respective search term counts.
    """

    subq = details_for_searched_term.order_by(None).subquery()
    distinct_magazine_names_and_count_for_searched_term = (
        db.session.query(subq.c.name, func.count())
        .group_by(subq.c.name)
        .order_by(subq.c.name)
    )

    return distinct_magazine_names_and_count_for_searched_term


def get_magazine_content_details_for_page_ids(page_ids):
    """Return found page IDs and their OCR content in one query, or {} for no IDs."""
    page_ids = list(page_ids)
    if not page_ids:
        return {}

    return dict(
        db.session.query(
            MagazineNumberContent.id, MagazineNumberContent.magazine_content
        )
        .filter(MagazineNumberContent.id.in_(page_ids))
        .all()
    )


def get_magazine_content_details(page_id=0):
    """
    Retrieve the content of a magazine page from the MagazineNumberContent table
    based on the provided page_id.

    Args:
        page_id (int): The rowid of the page to retrieve the content for.
        Defaults to 0.

    Returns:
        magazine_content_details (str): The content of the magazine page if
        found. If not found or if the parameter is of an invalid data type the
        string will be empty.
    """

    magazine_content_details = db.session.query(
        MagazineNumberContent.magazine_content
    ).filter(MagazineNumberContent.id == page_id)

    content = magazine_content_details.first()
    if content is not None:
        return content[0]

    return ""
