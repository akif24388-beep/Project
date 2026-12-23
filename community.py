import re
import sqlite3
from reading_lists import get_member_lists


from flask import (
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for
)

from werkzeug.security import check_password_hash

from auth import login_required
from db import get_db
from catalogue import BOOK_SELECT
from activity import STATUSES

MEMBER_SELECT = """
    SELECT
        u.id,
        u.name,
        u.username,
        u.bio,
        u.created_at,

        ge.name AS favourite_genre,

        (
            SELECT COUNT(*)
            FROM user_books ub
            WHERE ub.user_id = u.id
                AND ub.status = 'read'
        ) AS read_count,

        (
            SELECT COUNT(*)
            FROM reviews r
            WHERE r.user_id = u.id
        ) AS review_count,

        (
            SELECT COUNT(*)
            FROM follows f
            WHERE f.followed_id = u.id
        ) AS follower_count,

        (
            SELECT COUNT(*)
            FROM follows f
            WHERE f.follower_id = u.id
        ) AS following_count

    FROM users u

    LEFT JOIN genres ge
        ON ge.id = u.favourite_genre_id
"""


MEMBER_SORTS = {
    "popular": "follower_count DESC, u.username COLLATE NOCASE",
    "books": "read_count DESC, u.username COLLATE NOCASE",
    "reviews": "review_count DESC, u.username COLLATE NOCASE",
    "name": "u.name COLLATE NOCASE, u.id",
    "newest": "u.id DESC"
}


def members():

    q = request.args.get("q", "").strip()[:100]

    sort = request.args.get("sort", "popular")

    show = request.args.get("show", "all")

    if sort not in MEMBER_SORTS:
        sort = "popular"

    if show not in ("all", "following"):
        show = "all"

    if show == "following" and g.user is None:
        return redirect(url_for("routes.login"))

    sql = MEMBER_SELECT + """
        WHERE (
            instr(lower(u.name), lower(?)) > 0

            OR instr(lower(u.username), lower(?)) > 0

            OR ? = ''
        )
    """

    term = q.removeprefix("@")

    params = [term, term, term]

    if show == "following":

        sql += """
            AND EXISTS (
                SELECT 1
                FROM follows f
                WHERE f.follower_id = ?
                    AND f.followed_id = u.id
            )
        """

        params.append(g.user["id"])

    sql += " ORDER BY " + MEMBER_SORTS[sort]

    people = get_db().execute(
        sql,
        params
    ).fetchall()

    return render_template(
        "members.html",
        people=people,
        q=q,
        sort=sort,
        show=show
    )


def profile():

    if g.user is None:
        return redirect(url_for("routes.members"))

    return redirect(
        url_for(
            "routes.member_profile",
            username=g.user["username"]
        )
    )


def member_profile(username):

    db = get_db()

    member = db.execute(
        MEMBER_SELECT + " WHERE u.username = ?",
        (username,)
    ).fetchone()

    if member is None:
        abort(404)

    user_id = member["id"]

    own_profile = (
        g.user is not None
        and g.user["id"] == user_id
    )

    is_following = False


    if g.user is not None:

        is_following = db.execute("""
            SELECT 1

            FROM follows

            WHERE follower_id = ?
                AND followed_id = ?

        """, (
            g.user["id"],
            user_id
        )).fetchone() is not None


    stats = db.execute("""
        SELECT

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

        WHERE user_id = ?

    """, (user_id,)).fetchone()


    favourites = db.execute(
        BOOK_SELECT + """
            JOIN user_books ub
                ON ub.book_id = b.id

            WHERE ub.user_id = ?
                AND ub.is_favourite = 1

            ORDER BY ub.updated_at DESC, b.id DESC

            LIMIT 8

        """, (user_id,)
    ).fetchall()


    recent = db.execute("""
        SELECT
            b.title,
            b.slug,
            ub.status,
            ub.is_favourite,
            ub.rating,
            ub.updated_at

        FROM user_books ub

        JOIN books b
            ON b.id = ub.book_id

        WHERE ub.user_id = ?

        ORDER BY ub.updated_at DESC, b.id DESC

        LIMIT 15

    """, (user_id,)).fetchall()

    reviews = db.execute("""
        SELECT
            b.title,
            b.slug,
            r.body,
            r.updated_at,
            ub.rating

        FROM reviews r

        JOIN books b
            ON b.id = r.book_id

        LEFT JOIN user_books ub
            ON ub.user_id = r.user_id
            AND ub.book_id = r.book_id

        WHERE r.user_id = ?

        ORDER BY r.updated_at DESC, b.id DESC

        LIMIT 10

    """, (user_id,)).fetchall()


    return render_template(

        "profile.html",

        member=member,

        stats=stats,

        own_profile=own_profile,

        is_following=is_following,

        favourites=favourites,

        recent=recent,

        reviews=reviews,

        statuses=STATUSES,

        member_lists=get_member_lists(
            user_id,
            own_profile
        )

    )

@login_required
def follow_member(username):

    db = get_db()

    target = db.execute("""
        SELECT id, username

        FROM users

        WHERE username = ?

    """, (username,)).fetchone()

    if target is None:
        abort(404)

    if g.user["id"] == target["id"]:
        abort(
            400,
            description="You cannot follow yourself."
        )

    following = request.form.get("following")

    if following not in ("0", "1"):
        abort(
            400,
            description="Invalid follow action."
        )

    with db:

        if following == "1":

            db.execute("""
                INSERT INTO follows (
                    follower_id,
                    followed_id
                )

                VALUES (?, ?)

                ON CONFLICT(
                    follower_id,
                    followed_id
                )

                DO NOTHING

            """, (
                g.user["id"],
                target["id"]
            ))

        else:

            db.execute("""
                DELETE FROM follows

                WHERE follower_id = ?
                    AND followed_id = ?

            """, (
                g.user["id"],
                target["id"]
            ))

    return redirect(
        url_for(
            "routes.member_profile",
            username=target["username"]
        )
    )

@login_required
def settings():

    db = get_db()

    user_id = g.user["id"]

    account = db.execute("""
        SELECT
            name,
            username,
            email,
            bio,
            favourite_genre_id

        FROM users

        WHERE id = ?

    """, (user_id,)).fetchone()


    genres = db.execute("""
        SELECT id, name

        FROM genres

        ORDER BY name COLLATE NOCASE

    """).fetchall()


    values = dict(account)

    error = None

    status = 200


    if request.method == "POST":

        values = {
            "name": request.form.get(
                "name", ""
            ).strip(),

            "username": request.form.get(
                "username", ""
            ).strip(),

            "email": request.form.get(
                "email", ""
            ).strip().lower(),

            "bio": request.form.get(
                "bio", ""
            ).strip(),

            "favourite_genre_id": None
        }


        genre = request.form.get(
            "favourite_genre",
            ""
        )

        if genre:

            if genre not in {
                str(row["id"]) for row in genres
            }:

                error = "Choose a valid genre."

            else:

                values["favourite_genre_id"] = int(genre)

        if not 1 <= len(values["name"]) <= 80:

            error = "Enter a name between 1 and 80 characters."


        elif not re.fullmatch(
            r"[A-Za-z0-9_]{3,24}",
            values["username"]
        ):

            error = "Username must contain 3–24 letters, numbers or underscores."


        elif (
            len(values["email"]) > 254

            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                values["email"]
            )
        ):

            error = "Enter a valid email address."


        elif len(values["bio"]) > 1000:

            error = "Biography must be at most 1,000 characters."

        elif values["email"] != account["email"]:

            password = request.form.get(
                "current_password",
                ""
            )

            stored_hash = db.execute("""
                SELECT password
                FROM users
                WHERE id = ?

            """, (user_id,)).fetchone()["password"]

            if (
                not 0 < len(password) <= 128

                or not check_password_hash(
                    stored_hash,
                    password
                )
            ):

                error = "Enter your correct current password to change your email."


        if error:

            status = 400


        else:

            try:

                with db:

                    db.execute("""
                        UPDATE users

                        SET name = ?,
                            username = ?,
                            email = ?,
                            bio = ?,
                            favourite_genre_id = ?,
                            updated_at = CURRENT_TIMESTAMP

                        WHERE id = ?

                    """, (
                        values["name"],
                        values["username"],
                        values["email"],
                        values["bio"],
                        values["favourite_genre_id"],
                        user_id
                    ))


            except sqlite3.IntegrityError:

                error = "That username or email is already registered."

                status = 409


            else:

                flash(
                    "Your account settings have been saved."
                )

                return redirect(
                    url_for("routes.settings")
                )


    return render_template(
        "settings.html",
        values=values,
        genres=genres,
        error=error
    ), status

def init_community(blueprint):

    for path in (
        "/members",
        "/members.html"
    ):

        blueprint.add_url_rule(
            path,
            view_func=members
        )


    for path in (
        "/profile",
        "/profile.html"
    ):

        blueprint.add_url_rule(
            path,
            view_func=profile
        )


    blueprint.add_url_rule(
        "/profile/<username>",
        view_func=member_profile
    )


    blueprint.add_url_rule(
        "/profile/<username>/follow",
        view_func=follow_member,
        methods=["POST"]
    )


    for path in (
        "/settings",
        "/settings.html"
    ):

        blueprint.add_url_rule(
            path,
            view_func=settings,
            methods=["GET", "POST"]
        )