import re
import sqlite3

from datetime import date
from urllib.parse import urlsplit
from models import User

from flask import (
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for
)

from auth import login_required
from db import get_db

FIELDS = {

    "books": [
        ("title", "text", 300, True),
        ("slug", "text", 200, True),
        ("publication_year", "number", 9999, False),
        ("original_language", "text", 80, False),
        ("description", "textarea", 5000, False),
        ("cover_url", "url", 1000, False)
    ],

    "authors": [
        ("name", "text", 200, True),
        ("slug", "text", 200, True),
        ("birth_date", "date", 10, False),
        ("death_date", "date", 10, False),
        ("country", "text", 100, False),
        ("language", "text", 100, False),
        ("occupation", "text", 100, False),
        ("biography", "textarea", 6000, False),
        ("photo_url", "url", 1000, False)
    ],

    "genres": [
        ("name", "text", 80, True),
        ("description", "textarea", 1000, False)
    ],

    "editions": [
        ("book_id", "select", 0, True),
        ("isbn13", "text", 13, False),
        ("publisher", "text", 200, False),
        ("publication_year", "number", 9999, False),
        ("language", "text", 80, True),
        ("pages", "number", 100000, False),
        ("format", "select", 0, True),
        ("cover_url", "url", 1000, False)
    ],

    "articles": [
        ("title", "text", 200, True),
        ("slug", "text", 200, True),
        ("category", "text", 80, True),
        ("author_name", "text", 100, True),
        ("summary", "textarea", 1000, True),
        ("body", "textarea", 10000, True),
        ("image_url", "url", 1000, False),
        ("is_published", "select", 0, True),
        ("is_featured", "select", 0, True)
    ]
}

TABLES = {
    "books": "books",
    "authors": "authors",
    "genres": "genres",
    "editions": "book_editions",
    "articles": "journal_articles"
}

SECTIONS = {
    "overview": "Overview",
    "books": "Books",
    "authors": "Authors",
    "genres": "Genres",
    "editions": "Editions",
    "articles": "Journal",
    "users": "Members",
    "reviews": "Reviews",
    "lists": "Public lists",
    "copies": "Book copies",
    "loans": "Loans"
}

QUERIES = {

    "books": """
        SELECT id, title, slug, publication_year
        FROM books
        ORDER BY id DESC
    """,

    "authors": """
        SELECT id, name, slug, country
        FROM authors
        ORDER BY id DESC
    """,

    "genres": """
        SELECT id, name, description
        FROM genres
        ORDER BY id DESC
    """,

    "editions": """
        SELECT
            e.id,
            b.title,
            e.isbn13,
            e.language,
            e.format
        FROM book_editions e
        JOIN books b ON b.id = e.book_id
        ORDER BY e.id DESC
    """,

    "articles": """
        SELECT
            id,
            title,
            category,
            is_published,
            is_featured
        FROM journal_articles
        ORDER BY id DESC
    """,

    "users": """
        SELECT id, username, name, email, role
        FROM users
        ORDER BY id DESC
    """,

    "reviews": """
        SELECT
            r.user_id,
            r.book_id,
            u.username,
            b.title,
            r.body
        FROM reviews r
        JOIN users u ON u.id = r.user_id
        JOIN books b ON b.id = r.book_id
        ORDER BY
            r.updated_at DESC,
            r.user_id,
            r.book_id
    """,

    "lists": """
        SELECT
            l.id,
            l.title,
            u.username,
            l.description
        FROM reading_lists l
        JOIN users u ON u.id = l.user_id
        WHERE l.is_public = 1
        ORDER BY l.id DESC
    """,

    "copies": """
        SELECT
            c.id,
            b.title,
            u.username AS owner,
            c.condition,
            c.is_active
        FROM book_copies c
        JOIN book_editions e ON e.id = c.edition_id
        JOIN books b ON b.id = e.book_id
        JOIN users u ON u.id = c.owner_id
        ORDER BY c.id DESC
    """,

    "loans": """
        SELECT
            l.id,
            b.title,
            o.username AS owner,
            u.username AS borrower,
            l.status,
            l.due_date,
            l.returned_at
        FROM loans l
        JOIN book_copies c ON c.id = l.copy_id
        JOIN book_editions e ON e.id = c.edition_id
        JOIN books b ON b.id = e.book_id
        JOIN users o ON o.id = c.owner_id
        JOIN users u ON u.id = l.borrower_id
        ORDER BY l.id DESC
    """
}

DEPENDENCIES = {

    "books": [
        ("book_editions", "book_id"),
        ("user_books", "book_id"),
        ("reviews", "book_id"),
        ("reading_list_books", "book_id")
    ],

    "authors": [
        ("book_authors", "author_id")
    ],

    "genres": [
        ("book_genres", "genre_id"),
        ("users", "favourite_genre_id")
    ],

    "editions": [
        ("book_copies", "edition_id")
    ],

    "articles": []
}

def options():

    db = get_db()

    return {

        "book_id": [
            (str(r["id"]), r["title"])
            for r in db.execute("""
                SELECT id, title
                FROM books
                ORDER BY title COLLATE NOCASE
            """)
        ],

        "format": [
            (x, x.title())
            for x in (
                "paperback",
                "hardcover",
                "ebook",
                "audiobook"
            )
        ],

        "is_published": [
            ("0", "Draft"),
            ("1", "Published")
        ],

        "is_featured": [
            ("0", "No"),
            ("1", "Yes")
        ]
    }


def get_values(section):

    choices = options()
    values = {}

    for name, kind, maximum, required in FIELDS[section]:

        value = request.form.get(name, "").strip()

        label = name.replace("_", " ").title()


        if not value:

            if required:
                raise ValueError(label + " is required.")

            values[name] = None
            continue


        if kind == "select":

            if value not in {
                key for key, _ in choices[name]
            }:
                raise ValueError("Invalid " + label + ".")

            if name != "format":
                value = int(value)


        elif kind == "number":

            if (
                not value.isascii()
                or not value.isdigit()
                or len(value) > 6
            ):
                raise ValueError(
                    label + " must be a positive integer."
                )

            value = int(value)

            if not 1 <= value <= maximum:
                raise ValueError(
                    label + " is outside the allowed range."
                )


        else:

            if len(value) > maximum:
                raise ValueError(label + " is too long.")


            if kind == "date":
                date.fromisoformat(value)


            if kind == "url":

                parsed = urlsplit(value)

                if not (
                    value.startswith("/static/")
                    or (
                        parsed.scheme in ("http", "https")
                        and parsed.hostname
                    )
                ):
                    raise ValueError(
                        "Use an HTTP(S) image URL or /static/ path."
                    )


        if name == "slug":

            if not re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*",
                value
            ):
                raise ValueError(
                    "Slug must use lowercase letters, "
                    "numbers and hyphens."
                )


        if name == "isbn13":

            if not re.fullmatch(r"[0-9]{13}", value):
                raise ValueError(
                    "ISBN must contain exactly 13 digits."
                )


        values[name] = value


    return values


def selected_ids(name):

    result = []

    for value in request.form.getlist(name):

        if not re.fullmatch(r"[0-9]{1,10}", value):
            raise ValueError("Invalid author or genre.")

        number = int(value)

        if number not in result:
            result.append(number)

    return result

def require_admin_write(db):

    role = db.execute("""

        SELECT role

        FROM users

        WHERE id=?

    """, (g.user["id"],)).fetchone()


    if role is None or role["role"] != "admin":

        abort(403)

def save_record(section, record_id):

    db = get_db()

    table = TABLES[section]

    values = get_values(section)


    with db:

        db.execute("BEGIN IMMEDIATE")

        existing = None


        if record_id:

            existing = db.execute(
                f"SELECT * FROM {table} WHERE id=?",
                (record_id,)
            ).fetchone()

            if existing is None:
                abort(404)

        db.execute("BEGIN IMMEDIATE")

        require_admin_write(db)

        if section == "editions" and existing:

            used = db.execute(
                "SELECT 1 FROM book_copies WHERE edition_id=?",
                (record_id,)
            ).fetchone()

            if used and (
                values["book_id"] != existing["book_id"]
                or values["format"] != existing["format"]
            ):
                raise ValueError(
                    "Cannot change the book or format "
                    "of a lent or listed edition."
                )


        if existing:

            assignments = ", ".join(
                f"{key}=?" for key in values
            )


            if section in ("books", "articles"):

                assignments += (
                    ", updated_at=CURRENT_TIMESTAMP"
                )


            if (
                section == "articles"
                and values["is_published"]
                and not existing["is_published"]
            ):

                assignments += (
                    ", published_at=CURRENT_TIMESTAMP"
                )


            db.execute(
                f"UPDATE {table} SET {assignments} WHERE id=?",
                (*values.values(), record_id)
            )


        else:

            columns = ", ".join(values)

            placeholders = ", ".join(
                "?" for _ in values
            )


            record_id = db.execute(
                f"INSERT INTO {table} ({columns}) "
                f"VALUES ({placeholders})",
                tuple(values.values())
            ).lastrowid


        if section == "books":

            authors = selected_ids("author_ids")
            genres = selected_ids("genre_ids")


            old_authors = [

                r["author_id"]

                for r in db.execute("""
                    SELECT author_id
                    FROM book_authors
                    WHERE book_id=?
                    ORDER BY author_order
                """, (record_id,))

            ]


            authors = (
                [a for a in old_authors if a in authors]
                +
                [a for a in authors if a not in old_authors]
            )


            db.execute(
                "DELETE FROM book_authors WHERE book_id=?",
                (record_id,)
            )


            db.executemany("""
                INSERT INTO book_authors (
                    book_id,
                    author_id,
                    author_order
                )
                VALUES (?, ?, ?)
            """, [
                (record_id, a, i)
                for i, a in enumerate(authors, 1)
            ])


            db.execute(
                "DELETE FROM book_genres WHERE book_id=?",
                (record_id,)
            )


            db.executemany("""
                INSERT INTO book_genres (
                    book_id,
                    genre_id
                )
                VALUES (?, ?)
            """, [
                (record_id, genre)
                for genre in genres
            ])

def delete_record(section, record_id):

    db = get_db()


    with db:

        db.execute("BEGIN IMMEDIATE")


        for table, column in DEPENDENCIES[section]:

            exists = db.execute(
                f"SELECT 1 FROM {table} "
                f"WHERE {column}=? LIMIT 1",
                (record_id,)
            ).fetchone()


            if exists:

                raise ValueError(
                    "This record is in use and cannot be deleted."
                )


        cursor = db.execute(
            f"DELETE FROM {TABLES[section]} WHERE id=?",
            (record_id,)
        )


        if not cursor.rowcount:
            abort(404)

        db.execute("BEGIN IMMEDIATE")

        require_admin_write(db)

def moderate(section, action):

    db = get_db()

    record_id = request.form.get("id", type=int)


    with db:

        db.execute("BEGIN IMMEDIATE")


        if section == "users" and action == "role":

            role = request.form.get("role")


            if (
                role not in ("member", "admin")
                or record_id == g.user["id"]
            ):

                raise ValueError(
                    "Invalid role or attempt to change "
                    "your own role."
                )


            cursor = db.execute("""
                UPDATE users
                SET role=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """, (role, record_id))
            


        elif section == "reviews" and action == "remove":

            user_id = request.form.get(
                "user_id",
                type=int
            )

            book_id = request.form.get(
                "book_id",
                type=int
            )


            cursor = db.execute("""
                DELETE FROM reviews
                WHERE user_id=? AND book_id=?
            """, (user_id, book_id))


        elif section == "lists" and action == "hide":

            cursor = db.execute("""
                UPDATE reading_lists

                SET is_public=0,
                    updated_at=CURRENT_TIMESTAMP

                WHERE id=? AND is_public=1

            """, (record_id,))


            db.execute("""
                DELETE FROM reading_list_likes
                WHERE list_id=?
            """, (record_id,))


        else:

            abort(400)


        if not cursor.rowcount:

            abort(404)
        db.execute("BEGIN IMMEDIATE")

        require_admin_write(db)


@login_required
def admin_panel(section="overview"):

    current_user = User.from_row(g.user)

    if not current_user.is_admin():
        abort(403)

    if section not in SECTIONS:

        abort(404)


    db = get_db()

    if request.method == "POST":

        action = request.form.get("action")

        record_id = request.form.get("id", type=int)


        try:

            if section in TABLES and action == "save":

                if request.form.get("id") and (
                    record_id is None or record_id < 1
                ):
                    abort(400)

                save_record(section, record_id)


            elif section in TABLES and action == "delete":

                if record_id is None or record_id < 1:
                    abort(400)

                delete_record(section, record_id)


            else:

                moderate(section, action)


            flash("Changes saved successfully.")


        except ValueError as error:

            flash(str(error))


        except sqlite3.IntegrityError:

            flash(
                "Unable to save. "
                "Check unique values and linked records."
            )


        return redirect(
            url_for(
                "routes.admin_panel",
                section=section
            )
        )

    stats = {}
    rows = []

    has_next = False

    page = max(
        1,
        min(
            request.args.get("page", 1, type=int) or 1,
            1000000
        )
    )

    edit = {}

    authors = []
    genres = []

    author_ids = []
    genre_ids = []


    # Dashboard statistics.
    if section == "overview":

        for label, table in (

            ("Members", "users"),
            ("Books", "books"),
            ("Authors", "authors"),
            ("Genres", "genres"),
            ("Editions", "book_editions"),
            ("Reviews", "reviews"),
            ("Reading lists", "reading_lists"),
            ("Copies", "book_copies"),
            ("Loans", "loans"),
            ("Journal articles", "journal_articles")

        ):

            stats[label] = db.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

    else:

        rows = db.execute(

            QUERIES[section] + " LIMIT ? OFFSET ?",

            (51, (page - 1) * 50)

        ).fetchall()


        has_next = len(rows) > 50

        rows = rows[:50]

    if section in TABLES:

        edit_id = request.args.get("edit", type=int)


        if edit_id is not None:

            row = db.execute(
                f"SELECT * FROM {TABLES[section]} WHERE id=?",
                (edit_id,)
            ).fetchone()


            if row is None:

                abort(404)


            edit = dict(row)


        elif section == "articles":

            edit = {
                "author_name": "Booksd Editorial",
                "is_published": 0,
                "is_featured": 0
            }


        elif section == "editions":

            edit = {
                "format": "paperback"
            }

    if section == "books":

        authors = db.execute("""
            SELECT id, name
            FROM authors
            ORDER BY name COLLATE NOCASE
        """).fetchall()


        genres = db.execute("""
            SELECT id, name
            FROM genres
            ORDER BY name COLLATE NOCASE
        """).fetchall()


        if edit.get("id"):

            author_ids = [

                r["author_id"]

                for r in db.execute("""
                    SELECT author_id
                    FROM book_authors
                    WHERE book_id=?
                """, (edit["id"],))

            ]


            genre_ids = [

                r["genre_id"]

                for r in db.execute("""
                    SELECT genre_id
                    FROM book_genres
                    WHERE book_id=?
                """, (edit["id"],))

            ]


    return render_template(

        "admin.html",

        section=section,
        sections=SECTIONS,
        stats=stats,
        rows=rows,
        fields=FIELDS.get(section, []),
        edit=edit,
        options=options(),
        authors=authors,
        genres=genres,
        author_ids=author_ids,
        genre_ids=genre_ids,
        page=page,
        has_next=has_next
    )

def init_admin(blueprint):

    blueprint.add_url_rule(

        "/admin",

        defaults={"section": "overview"},

        view_func=admin_panel,

        methods=["GET", "POST"]
    )


    blueprint.add_url_rule(

        "/admin.html",

        defaults={"section": "overview"},

        view_func=admin_panel,

        methods=["GET", "POST"]
    )


    blueprint.add_url_rule(

        "/admin/<section>",

        view_func=admin_panel,

        methods=["GET", "POST"]
    )