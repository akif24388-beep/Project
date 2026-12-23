from flask import abort, redirect, render_template, request, url_for
from db import get_db
from activity import get_book_activity
from reading_lists import get_owned_lists
from borrowing import get_available_copy_count
from models import Book

BOOK_SELECT = """
    SELECT b.*,
        (SELECT GROUP_CONCAT(name, ', ') FROM (
            SELECT a.name FROM book_authors ba
            JOIN authors a ON a.id = ba.author_id
            WHERE ba.book_id = b.id
            ORDER BY ba.author_order
        )) AS author_names,

        (SELECT GROUP_CONCAT(g.name, ', ')
         FROM book_genres bg
         JOIN genres g ON g.id = bg.genre_id
         WHERE bg.book_id = b.id) AS genre_names

    FROM books b
"""


SORTS = {
    "added": "b.id DESC",
    "newest": "b.publication_year IS NULL, b.publication_year DESC, b.id DESC",
    "oldest": "b.publication_year IS NULL, b.publication_year ASC, b.id",
    "title": "b.title COLLATE NOCASE, b.id"
}


YEARS = {
    "classic": "b.publication_year < 1900",
    "modern": "b.publication_year BETWEEN 1900 AND 1999",
    "recent": "b.publication_year >= 2000"
}

def get_books(
    q="",
    genre_id=None,
    year="",
    sort="added",
    author_id=None,
    limit=None
):
    sql = BOOK_SELECT
    conditions = []
    params = []

    if q:
        conditions.append("""
            (
                instr(lower(b.title), lower(?)) > 0
                OR EXISTS (
                    SELECT 1
                    FROM book_authors ba
                    JOIN authors a ON a.id = ba.author_id
                    WHERE ba.book_id = b.id
                    AND instr(lower(a.name), lower(?)) > 0
                )
            )
        """)

        params.extend([q, q])

    if genre_id is not None:
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM book_genres bg
                WHERE bg.book_id = b.id
                AND bg.genre_id = ?
            )
        """)

        params.append(genre_id)

    if author_id is not None:
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM book_authors ba
                WHERE ba.book_id = b.id
                AND ba.author_id = ?
            )
        """)

        params.append(author_id)

    if year in YEARS:
        conditions.append(YEARS[year])

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    sql += " ORDER BY " + SORTS.get(
        sort,
        SORTS["added"]
    )

    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)

    return get_db().execute(
        sql,
        params
    ).fetchall()


def home():
    recent_books = get_books(limit=4)

    return render_template(
        "booksd.html",
        recent_books=recent_books
    )


def book():
    q = request.args.get("q", "").strip()[:100]
    genre_id = request.args.get("genre", type=int)
    year = request.args.get("year", "")
    sort = request.args.get("sort", "added")

    if year not in YEARS:
        year = ""

    if sort not in SORTS:
        sort = "added"

    genres = get_db().execute("""
        SELECT *
        FROM genres
        ORDER BY name COLLATE NOCASE
    """).fetchall()

    books = get_books(
        q=q,
        genre_id=genre_id,
        year=year,
        sort=sort
    )

    return render_template(
        "books.html",
        books=books,
        genres=genres,
        q=q,
        genre_id=genre_id,
        year=year,
        sort=sort
    )


def find_book():

    q = request.args.get("q", "").strip()[:100]

    book = Book.find_exact(get_db(), q)

    if book is not None:

        return redirect(
            url_for(
                "routes.book_detail",
                slug=book.slug
            )
        )

    return redirect(
        url_for("routes.search", q=q)
    )


def book_detail(slug):

    db = get_db()


    book = db.execute("""
        SELECT *

        FROM books

        WHERE slug = ?

    """, (slug,)).fetchone()


    if book is None:

        abort(404)


    authors = db.execute("""
        SELECT a.*

        FROM authors a

        JOIN book_authors ba
            ON ba.author_id = a.id

        WHERE ba.book_id = ?

        ORDER BY ba.author_order

    """, (book["id"],)).fetchall()


    genres = db.execute("""
        SELECT g.*

        FROM genres g

        JOIN book_genres bg
            ON bg.genre_id = g.id

        WHERE bg.book_id = ?

        ORDER BY g.name

    """, (book["id"],)).fetchall()


    editions = db.execute("""
        SELECT *

        FROM book_editions

        WHERE book_id = ?

        ORDER BY publication_year DESC, id

    """, (book["id"],)).fetchall()


    activity = get_book_activity(book["id"])


    return render_template(

        "book_detail.html",

        book=book,

        authors=authors,

        genres=genres,

        editions=editions,

        activity=get_book_activity(book["id"]),

        owned_lists=get_owned_lists(),

        available_copies=get_available_copy_count(
            book["id"]
        )

    )


def author(author_id):
    db = get_db()

    author = db.execute("""
        SELECT *
        FROM authors
        WHERE id = ?
    """, (author_id,)).fetchone()

    if author is None:
        abort(404)

    genres = db.execute("""
        SELECT DISTINCT g.id, g.name
        FROM genres g
        JOIN book_genres bg
            ON bg.genre_id = g.id
        JOIN book_authors ba
            ON ba.book_id = bg.book_id
        WHERE ba.author_id = ?
        ORDER BY g.name
    """, (author_id,)).fetchall()

    books = get_books(
        author_id=author_id,
        sort="oldest"
    )

    return render_template(
        "author.html",
        author=author,
        books=books,
        genres=genres
    )


def legacy_book_detail():
    row = get_db().execute("""
        SELECT slug
        FROM books
        ORDER BY (slug = 'dune') DESC, id
        LIMIT 1
    """).fetchone()

    if row is None:
        return redirect(url_for("routes.book"))

    return redirect(
        url_for(
            "routes.book_detail",
            slug=row["slug"]
        )
    )


def legacy_author():
    row = get_db().execute("""
        SELECT id
        FROM authors
        ORDER BY (slug = 'jane-austen') DESC, id
        LIMIT 1
    """).fetchone()

    if row is None:
        return redirect(url_for("routes.book"))

    return redirect(
        url_for(
            "routes.author",
            author_id=row["id"]
        )
    )


def init_catalogue(blueprint):

    for path in (
        "/",
        "/home",
        "/booksd.html",
        "/index.html"
    ):
        blueprint.add_url_rule(
            path,
            view_func=home
        )

    for path in (
        "/books",
        "/book",
        "/books.html"
    ):
        blueprint.add_url_rule(
            path,
            view_func=book
        )

    blueprint.add_url_rule(
        "/find-book",
        view_func=find_book
    )

    blueprint.add_url_rule(
        "/book/<slug>",
        view_func=book_detail
    )

    blueprint.add_url_rule(
        "/author/<int:author_id>",
        view_func=author
    )

    for path in (
        "/book-detail",
        "/book_detail.html"
    ):
        blueprint.add_url_rule(
            path,
            view_func=legacy_book_detail
        )

    for path in (
        "/author",
        "/author.html"
    ):
        blueprint.add_url_rule(
            path,
            view_func=legacy_author
        )