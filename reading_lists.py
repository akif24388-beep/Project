from flask import (
    abort, flash, g, redirect,
    render_template, request, url_for
)

from auth import login_required
from db import get_db
from models import ReadingList


LIST_SELECT = """
    SELECT
        l.*,

        u.name AS owner_name,

        u.username AS owner_username,

        (
            SELECT COUNT(*)

            FROM reading_list_books lb

            WHERE lb.list_id = l.id

        ) AS book_count,

        (
            SELECT COUNT(*)

            FROM reading_list_likes ll

            WHERE ll.list_id = l.id

        ) AS like_count

    FROM reading_lists l

    JOIN users u
        ON u.id = l.user_id
"""


SORTS = {
    "newest": "l.id DESC",
    "popular": "like_count DESC, l.id DESC",
    "title": "l.title COLLATE NOCASE, l.id"
}



def get_list_previews(lists):

    db = get_db()

    result = {}

    for item in lists:

        result[item["id"]] = db.execute("""
            SELECT
                b.title,
                b.cover_url

            FROM reading_list_books lb

            JOIN books b
                ON b.id = lb.book_id

            WHERE lb.list_id = ?

            ORDER BY lb.id

            LIMIT 4

        """, (item["id"],)).fetchall()

    return result



def get_owned_lists():

    if g.user is None:
        return []

    return get_db().execute("""
        SELECT id, title

        FROM reading_lists

        WHERE user_id = ?

        ORDER BY title COLLATE NOCASE, id

    """, (g.user["id"],)).fetchall()



def get_member_lists(user_id, own_profile=False):

    sql = LIST_SELECT + " WHERE l.user_id = ?"

    if not own_profile:
        sql += " AND l.is_public = 1"

    return get_db().execute(
        sql + " ORDER BY l.id DESC",
        (user_id,)
    ).fetchall()



def list_directory():

    q = request.args.get("q", "").strip()[:100]

    show = request.args.get("show", "all")

    sort = request.args.get("sort", "newest")


    if show not in ("all", "mine"):
        show = "all"

    if sort not in SORTS:
        sort = "newest"

    if show == "mine" and g.user is None:
        return redirect(url_for("routes.login"))


    sql = LIST_SELECT + """
        WHERE (

            instr(lower(l.title), lower(?)) > 0

            OR instr(lower(l.description), lower(?)) > 0

            OR instr(lower(u.username), lower(?)) > 0

        )
    """

    params = [q, q, q]

    if show == "mine":

        sql += " AND l.user_id = ?"

        params.append(g.user["id"])

    else:

        sql += " AND l.is_public = 1"


    lists = get_db().execute(
        sql + " ORDER BY " + SORTS[sort],
        params
    ).fetchall()


    return render_template(
        "lists.html",
        lists=lists,
        previews=get_list_previews(lists),
        q=q,
        show=show,
        sort=sort
    )



def get_visible_list(list_id):

    item = get_db().execute(
        LIST_SELECT + " WHERE l.id = ?",
        (list_id,)
    ).fetchone()

    if item is None:
        abort(404)

    reading_list = ReadingList.from_row(item)

    user_id = g.user["id"] if g.user is not None else None

    if not reading_list.can_view(user_id):
        abort(404)

    return item



def get_owned_list(list_id):

    item = get_visible_list(list_id)

    if (
        g.user is None
        or item["user_id"] != g.user["id"]
    ):
        abort(403)

    return item



def list_detail(list_id):

    from catalogue import BOOK_SELECT

    db = get_db()

    item = get_visible_list(list_id)

    own_list = (
        g.user is not None
        and item["user_id"] == g.user["id"]
    )



    books = db.execute(
        BOOK_SELECT + """
            JOIN reading_list_books lb
                ON lb.book_id = b.id

            WHERE lb.list_id = ?

            ORDER BY lb.id

        """, (list_id,)
    ).fetchall()



    available = []

    if own_list:

        available = db.execute("""
            SELECT id, title

            FROM books b

            WHERE NOT EXISTS (

                SELECT 1

                FROM reading_list_books lb

                WHERE lb.list_id = ?

                AND lb.book_id = b.id

            )

            ORDER BY title COLLATE NOCASE

        """, (list_id,)).fetchall()



    liked = False

    if g.user is not None and item["is_public"]:

        liked = db.execute("""
            SELECT 1

            FROM reading_list_likes

            WHERE list_id = ?
                AND user_id = ?

        """, (
            list_id,
            g.user["id"]

        )).fetchone() is not None


    return render_template(
        "list_detail.html",
        item=item,
        books=books,
        available=available,
        own_list=own_list,
        liked=liked
    )



def list_values():

    title = request.form.get(
        "title", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    is_public = request.form.get("is_public")


    if not 1 <= len(title) <= 80:

        abort(
            400,
            description="List title must be 1–80 characters."
        )

    if len(description) > 300:

        abort(
            400,
            description="Description must be at most 300 characters."
        )

    if is_public not in ("0", "1"):

        abort(
            400,
            description="Invalid visibility."
        )

    return title, description, int(is_public)



@login_required
def create_list():

    title, description, is_public = list_values()

    db = get_db()

    with db:

        result = db.execute("""
            INSERT INTO reading_lists (

                user_id,
                title,
                description,
                is_public

            )

            VALUES (?, ?, ?, ?)

        """, (
            g.user["id"],
            title,
            description,
            is_public
        ))

    flash("Your reading list has been created.")

    return redirect(
        url_for(
            "routes.list_detail",
            list_id=result.lastrowid
        )
    )



@login_required
def edit_list(list_id):

    get_owned_list(list_id)

    title, description, is_public = list_values()

    db = get_db()

    with db:

        db.execute("""
            UPDATE reading_lists

            SET title = ?,
                description = ?,
                is_public = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
                AND user_id = ?

        """, (
            title,
            description,
            is_public,
            list_id,
            g.user["id"]
        ))



        if not is_public:

            db.execute("""
                DELETE FROM reading_list_likes

                WHERE list_id = ?

            """, (list_id,))


    flash("Your reading list has been updated.")

    return redirect(
        url_for(
            "routes.list_detail",
            list_id=list_id
        )
    )



@login_required
def delete_list(list_id):

    get_owned_list(list_id)

    db = get_db()

    with db:

        db.execute("""
            DELETE FROM reading_lists

            WHERE id = ?
                AND user_id = ?

        """, (
            list_id,
            g.user["id"]
        ))


    flash("Your reading list has been deleted.")

    return redirect(
        url_for(
            "routes.list",
            show="mine"
        )
    )



@login_required
def add_list_book():

    list_id = request.form.get(
        "list_id",
        type=int
    )

    book_id = request.form.get(
        "book_id",
        type=int
    )


    if list_id is None or book_id is None:

        abort(
            400,
            description="Choose a list and a book."
        )

    get_owned_list(list_id)

    db = get_db()


    book = db.execute("""
        SELECT 1

        FROM books

        WHERE id = ?

    """, (book_id,)).fetchone()

    if book is None:
        abort(404)


    with db:

        result = db.execute("""
            INSERT INTO reading_list_books (
                list_id,
                book_id
            )

            VALUES (?, ?)

            ON CONFLICT(list_id, book_id)
            DO NOTHING

        """, (
            list_id,
            book_id
        ))


        if result.rowcount:

            db.execute("""
                UPDATE reading_lists

                SET updated_at = CURRENT_TIMESTAMP

                WHERE id = ?

            """, (list_id,))


    if result.rowcount:

        flash("Book added to your list.")

    else:

        flash("This book is already in your list.")


    return redirect(
        url_for(
            "routes.list_detail",
            list_id=list_id
        )
    )



@login_required
def remove_list_book(list_id, book_id):

    get_owned_list(list_id)

    db = get_db()

    with db:

        db.execute("""
            DELETE FROM reading_list_books

            WHERE list_id = ?
                AND book_id = ?

        """, (
            list_id,
            book_id
        ))


        db.execute("""
            UPDATE reading_lists

            SET updated_at = CURRENT_TIMESTAMP

            WHERE id = ?

        """, (list_id,))


    flash("Book removed from your list.")

    return redirect(
        url_for(
            "routes.list_detail",
            list_id=list_id
        )
    )



@login_required
def like_list(list_id):

    liked = request.form.get("liked")


    if liked not in ("0", "1"):

        abort(
            400,
            description="Invalid like action."
        )


    db = get_db()


    with db:

        db.execute("BEGIN IMMEDIATE")


        item = get_visible_list(list_id)


        if not item["is_public"]:

            abort(
                400,
                description="Only public lists can be liked."
            )


        if liked == "1":

            db.execute("""

                INSERT INTO reading_list_likes (
                    list_id,
                    user_id
                )

                VALUES (?, ?)

                ON CONFLICT(list_id, user_id)
                DO NOTHING

            """, (
                list_id,
                g.user["id"]
            ))


        else:

            db.execute("""

                DELETE FROM reading_list_likes

                WHERE list_id = ?

                AND user_id = ?

            """, (
                list_id,
                g.user["id"]
            ))


    return redirect(
        url_for(
            "routes.list_detail",
            list_id=list_id
        )
    )


def legacy_list_detail():

    return redirect(url_for("routes.list"))



def init_lists(blueprint):

    for path in (
        "/lists",
        "/list",
        "/lists.html"
    ):

        blueprint.add_url_rule(
            path,
            endpoint="list",
            view_func=list_directory
        )


    for path in (
        "/list-detail",
        "/list_detail.html"
    ):

        blueprint.add_url_rule(
            path,
            view_func=legacy_list_detail
        )


    blueprint.add_url_rule(
        "/lists/<int:list_id>",
        view_func=list_detail
    )

    blueprint.add_url_rule(
        "/lists/create",
        view_func=create_list,
        methods=["POST"]
    )

    blueprint.add_url_rule(
        "/lists/<int:list_id>/edit",
        view_func=edit_list,
        methods=["POST"]
    )

    blueprint.add_url_rule(
        "/lists/<int:list_id>/delete",
        view_func=delete_list,
        methods=["POST"]
    )

    blueprint.add_url_rule(
        "/lists/add-book",
        view_func=add_list_book,
        methods=["POST"]
    )

    blueprint.add_url_rule(
        "/lists/<int:list_id>/books/<int:book_id>/remove",
        view_func=remove_list_book,
        methods=["POST"]
    )

    blueprint.add_url_rule(
        "/lists/<int:list_id>/like",
        view_func=like_list,
        methods=["POST"]
    )