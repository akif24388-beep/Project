from flask import (
    abort,
    flash,
    g,
    redirect,
    request,
    url_for
)

from auth import login_required
from db import get_db
from utils import parse_reading_activity

STATUSES = {
    "want_to_read": "Want to read",
    "reading": "Currently reading",
    "read": "Finished reading"
}


def get_book_activity(book_id):

    db = get_db()

    stats = db.execute("""
        SELECT

            COUNT(
                CASE WHEN status = 'read'
                THEN 1 END
            ) AS read_count,

            COUNT(
                CASE WHEN status = 'reading'
                THEN 1 END
            ) AS reading_count,

            COUNT(
                CASE WHEN status = 'want_to_read'
                THEN 1 END
            ) AS want_count,

            COUNT(
                CASE WHEN is_favourite = 1
                THEN 1 END
            ) AS favourite_count,

            COUNT(rating) AS rating_count,

            AVG(rating) AS average_rating

        FROM user_books

        WHERE book_id = ?

    """, (book_id,)).fetchone()


    review_count = db.execute("""
        SELECT COUNT(*)
        FROM reviews
        WHERE book_id = ?

    """, (book_id,)).fetchone()[0]


    reviews = db.execute("""
        SELECT
            r.body,
            r.updated_at,
            u.username,
            u.name,
            ub.rating

        FROM reviews r

        JOIN users u
            ON u.id = r.user_id

        LEFT JOIN user_books ub
            ON ub.user_id = r.user_id
            AND ub.book_id = r.book_id

        WHERE r.book_id = ?

        ORDER BY
            r.updated_at DESC,
            r.user_id DESC

        LIMIT 20

    """, (book_id,)).fetchall()


    personal = None

    own_review = None


    if g.user is not None:

        user_id = g.user["id"]

        personal = db.execute("""
            SELECT
                status,
                is_favourite,
                rating

            FROM user_books

            WHERE user_id = ?
                AND book_id = ?

        """, (
            user_id,
            book_id
        )).fetchone()


        own_review = db.execute("""
            SELECT body

            FROM reviews

            WHERE user_id = ?
                AND book_id = ?

        """, (
            user_id,
            book_id
        )).fetchone()


    return {
        "stats": stats,
        "personal": personal,
        "own_review": own_review,
        "reviews": reviews,
        "review_count": review_count,
        "statuses": STATUSES
    }


def find_book_id(slug):

    book = get_db().execute("""
        SELECT id
        FROM books
        WHERE slug = ?

    """, (slug,)).fetchone()


    if book is None:

        abort(404)


    return book["id"]


@login_required
def save_activity(slug):

    db = get_db()

    book_id = find_book_id(slug)

    user_id = g.user["id"]


    status = request.form.get("status")

    rating = request.form.get("rating")

    favourite = request.form.get(
        "is_favourite",
        "0"
    )


    try:

        status, rating, favourite = parse_reading_activity(
        status,
        rating,
        favourite,
        STATUSES
    )

    except ValueError as error:

        abort(400, description=str(error))


    with db:
        if (
            status is None
            and rating is None
            and favourite == 0
        ):

            db.execute("""
                DELETE FROM user_books
                WHERE user_id = ?
                    AND book_id = ?

            """, (
                user_id,
                book_id
            ))


        else:

            db.execute("""
                INSERT INTO user_books (
                    user_id,
                    book_id,
                    status,
                    is_favourite,
                    rating
                )

                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(user_id, book_id)
                DO UPDATE SET

                    status = excluded.status,

                    is_favourite =
                        excluded.is_favourite,

                    rating = excluded.rating,

                    updated_at = CURRENT_TIMESTAMP

            """, (
                user_id,
                book_id,
                status,
                favourite,
                rating
            ))


    flash("Reading activity saved.")

    return redirect(
        url_for(
            "routes.book_detail",
            slug=slug
        )
    )

@login_required
def save_review(slug):

    db = get_db()

    book_id = find_book_id(slug)

    user_id = g.user["id"]


    body = request.form.get(
        "body",
        ""
    ).strip()


    if not 1 <= len(body) <= 2000:

        abort(
            400,
            description="Enter a review of 1 to 2000 characters."
        )


    with db:

        db.execute("""
            INSERT INTO reviews (
                user_id,
                book_id,
                body
            )

            VALUES (?, ?, ?)

            ON CONFLICT(user_id, book_id)
            DO UPDATE SET

                body = excluded.body,

                updated_at = CURRENT_TIMESTAMP

        """, (
            user_id,
            book_id,
            body
        ))


    flash("Your review has been saved.")

    return redirect(
        url_for(
            "routes.book_detail",
            slug=slug
        )
    )

@login_required
def delete_review(slug):

    db = get_db()

    book_id = find_book_id(slug)


    with db:

        db.execute("""
            DELETE FROM reviews

            WHERE user_id = ?
                AND book_id = ?

        """, (
            g.user["id"],
            book_id
        ))


    flash("Your review has been removed.")

    return redirect(
        url_for(
            "routes.book_detail",
            slug=slug
        )
    )

def init_activity(blueprint):

    blueprint.add_url_rule(
        "/book/<slug>/activity",
        view_func=save_activity,
        methods=["POST"]
    )


    blueprint.add_url_rule(
        "/book/<slug>/review",
        view_func=save_review,
        methods=["POST"]
    )


    blueprint.add_url_rule(
        "/book/<slug>/review/delete",
        view_func=delete_review,
        methods=["POST"]
    )