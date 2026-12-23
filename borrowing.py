from datetime import date, timedelta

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
from models import Loan

CONDITIONS = {
    "like_new": "Like new",
    "very_good": "Very good",
    "good": "Good",
    "fair": "Fair"
}


COPY_SELECT = """
    SELECT
        c.*,
        e.language,
        e.format,
        e.publication_year AS edition_year,

        b.id AS book_id,
        b.title,
        b.slug,
        b.cover_url,

        u.username AS owner_username,

        COALESCE(
            l.status,
            'available'
        ) AS loan_status,

        (
            SELECT GROUP_CONCAT(a.name, ', ')

            FROM book_authors ba

            JOIN authors a
                ON a.id = ba.author_id

            WHERE ba.book_id = b.id

        ) AS author_names

    FROM book_copies c

    JOIN book_editions e
        ON e.id = c.edition_id

    JOIN books b
        ON b.id = e.book_id

    JOIN users u
        ON u.id = c.owner_id

    LEFT JOIN loans l
        ON l.copy_id = c.id

        AND l.status IN (
            'pending',
            'borrowed'
        )
"""

LOAN_SELECT = """
    SELECT
        l.*,
        c.owner_id,
        c.condition,
        b.title,
        b.slug,

        owner.username AS owner_username,

        borrower.username AS borrower_username

    FROM loans l

    JOIN book_copies c
        ON c.id = l.copy_id

    JOIN book_editions e
        ON e.id = c.edition_id

    JOIN books b
        ON b.id = e.book_id

    JOIN users owner
        ON owner.id = c.owner_id

    JOIN users borrower
        ON borrower.id = l.borrower_id
"""

def get_available_copy_count(book_id):

    return get_db().execute("""
        SELECT COUNT(*)

        FROM book_copies c

        JOIN book_editions e
            ON e.id = c.edition_id

        WHERE e.book_id = ?

            AND c.is_active = 1

            AND NOT EXISTS (

                SELECT 1

                FROM loans l

                WHERE l.copy_id = c.id

                    AND l.status IN (
                        'pending',
                        'borrowed'
                    )

            )

    """, (book_id,)).fetchone()[0]


def borrowing():

    db = get_db()

    tab = request.args.get(
        "tab", "browse"
    )

    q = request.args.get(
        "q", ""
    ).strip()[:100]

    genre_id = request.args.get(
        "genre",
        type=int
    )

    book_id = request.args.get(
        "book_id",
        type=int
    )

    availability = request.args.get(
        "availability",
        "all"
    )


    if tab not in (
        "browse",
        "requests",
        "loans",
        "history",
        "copies"
    ):

        tab = "browse"


    if tab != "browse" and g.user is None:

        return redirect(
            url_for("routes.login")
        )


    copies = []

    records = []

    editions = []

    if tab == "browse":

        sql = COPY_SELECT + """
            WHERE c.is_active = 1

            AND (

                instr(lower(b.title), lower(?)) > 0

                OR instr(lower(u.username), lower(?)) > 0

                OR EXISTS (

                    SELECT 1

                    FROM book_authors ba

                    JOIN authors a
                        ON a.id = ba.author_id

                    WHERE ba.book_id = b.id

                    AND instr(lower(a.name), lower(?)) > 0

                )

            )
        """

        params = [q, q, q]


        if genre_id is not None:

            sql += """
                AND EXISTS (

                    SELECT 1

                    FROM book_genres bg

                    WHERE bg.book_id = b.id

                    AND bg.genre_id = ?

                )
            """

            params.append(genre_id)


        if book_id is not None:

            sql += " AND b.id = ?"

            params.append(book_id)


        if availability == "available":

            sql += " AND l.id IS NULL"


        copies = db.execute(

            sql + " ORDER BY b.title COLLATE NOCASE, c.id",

            params

        ).fetchall()

    elif tab == "copies":

        copies = db.execute(

            COPY_SELECT

            + " WHERE c.owner_id = ? ORDER BY c.id DESC",

            (g.user["id"],)

        ).fetchall()


        editions = db.execute("""
            SELECT
                e.id,
                e.language,
                e.format,
                e.publication_year,
                b.title

            FROM book_editions e

            JOIN books b
                ON b.id = e.book_id

            WHERE e.format IN (
                'paperback',
                'hardcover'
            )

            ORDER BY b.title COLLATE NOCASE, e.id

        """).fetchall()

    else:

        filters = {
            "requests": "l.status = 'pending'",

            "loans": "l.status = 'borrowed'",

            "history": "l.status IN ('returned', 'cancelled', 'rejected')"
        }


        user_id = g.user["id"]


        records = db.execute(

            LOAN_SELECT

            + " WHERE (l.borrower_id = ? OR c.owner_id = ?) AND "

            + filters[tab]

            + " ORDER BY l.id DESC",

            (user_id, user_id)

        ).fetchall()


    genres = db.execute("""
        SELECT id, name
        FROM genres
        ORDER BY name
    """).fetchall()


    return render_template(

        "borrowing.html",

        tab=tab,

        copies=copies,

        records=records,

        editions=editions,

        genres=genres,

        conditions=CONDITIONS,

        q=q,

        genre_id=genre_id,

        book_id=book_id,

        availability=availability,

        today=date.today().isoformat()

    )

@login_required
def offer_copy():

    db = get_db()

    edition_id = request.form.get(
        "edition_id",
        type=int
    )

    condition = request.form.get("condition")


    if edition_id is None or condition not in CONDITIONS:

        abort(
            400,
            description=(
                "Choose a physical edition "
                "and a valid condition."
            )
        )


    with db:

        db.execute("BEGIN IMMEDIATE")


        edition = db.execute("""

            SELECT id
            FROM book_editions

            WHERE id = ?

            AND format IN (
                'paperback',
                'hardcover'
            )

        """, (edition_id,)).fetchone()


        if edition is None:

            abort(
                400,
                description="Choose a valid physical edition."
            )


        db.execute("""

            INSERT INTO book_copies (
                edition_id,
                owner_id,
                condition
            )

            VALUES (?, ?, ?)

        """, (
            edition_id,
            g.user["id"],
            condition
        ))


    flash("Your copy is now listed.")


    return redirect(
        url_for(
            "routes.borrowing",
            tab="copies"
        )
    )

@login_required
def change_copy(copy_id):

    db = get_db()

    active = request.form.get("is_active")


    if active not in ("0", "1"):

        abort(
            400,
            description="Invalid availability."
        )


    with db:

        db.execute("BEGIN IMMEDIATE")


        copy = db.execute("""
            SELECT id

            FROM book_copies

            WHERE id = ?

                AND owner_id = ?

        """, (
            copy_id,
            g.user["id"]
        )).fetchone()


        if copy is None:
            abort(404)


        busy = db.execute("""
            SELECT 1

            FROM loans

            WHERE copy_id = ?

                AND status IN (
                    'pending',
                    'borrowed'
                )

        """, (copy_id,)).fetchone()


        if busy is not None:

            abort(
                409,
                description="Resolve the current request or loan first."
            )


        db.execute("""
            UPDATE book_copies

            SET is_active = ?

            WHERE id = ?

        """, (
            int(active),
            copy_id
        ))


    flash("Copy availability updated.")

    return redirect(
        url_for(
            "routes.borrowing",
            tab="copies"
        )
    )

@login_required
def request_loan(copy_id):

    db = get_db()

    duration = request.form.get(
        "duration"
    )


    if duration not in ("7", "14", "21"):

        abort(
            400,
            description="Choose 7, 14 or 21 days."
        )


    with db:

        db.execute("BEGIN IMMEDIATE")


        copy = db.execute("""
            SELECT *

            FROM book_copies

            WHERE id = ?

        """, (copy_id,)).fetchone()


        if copy is None or not copy["is_active"]:

            abort(404)


        if copy["owner_id"] == g.user["id"]:

            abort(
                400,
                description="You cannot borrow your own copy."
            )


        busy = db.execute("""
            SELECT 1

            FROM loans

            WHERE copy_id = ?

                AND status IN (
                    'pending',
                    'borrowed'
                )

        """, (copy_id,)).fetchone()


        if busy is not None:

            abort(
                409,
                description="This copy is no longer available."
            )


        db.execute("""
            INSERT INTO loans (

                copy_id,
                borrower_id,
                duration_days

            )

            VALUES (?, ?, ?)

        """, (
            copy_id,
            g.user["id"],
            int(duration)
        ))


    flash("Loan requested. The owner must approve it.")

    return redirect(
        url_for(
            "routes.borrowing",
            tab="requests"
        )
    )

@login_required
def loan_action(loan_id):

    db = get_db()

    user_id = g.user["id"]

    action = request.form.get("action")


    rules = {

        "approve": ("pending", "owner"),

        "reject": ("pending", "owner"),

        "cancel": ("pending", "borrower"),

        "return": ("borrowed", "owner")

    }


    if action not in rules:

        abort(
            400,
            description="Invalid loan action."
        )


    expected_status, required_role = rules[action]


    with db:

        db.execute("BEGIN IMMEDIATE")


        loan = db.execute(

            LOAN_SELECT

            + " WHERE l.id = ? AND (l.borrower_id = ? OR c.owner_id = ?)",

            (
                loan_id,
                user_id,
                user_id
            )

        ).fetchone()


        if loan is None:
            abort(404)


        role_id = (

            loan["owner_id"]

            if required_role == "owner"

            else loan["borrower_id"]

        )


        if user_id != role_id:

            abort(403)


        if loan["status"] != expected_status:

            abort(
                409,
                description="This loan action is no longer available."
            )

        if action == "approve":

            loan_model = Loan.from_row(loan)

            due_date = loan_model.calculate_due_date()

            db.execute("""
UPDATE loans SET status = 'borrowed',
        borrowed_at = CURRENT_TIMESTAMP, due_date = ?,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = ?
""", (due_date, loan_id))

        elif action == "return":

            db.execute("""
                UPDATE loans

                SET status = 'returned',

                    returned_at = CURRENT_TIMESTAMP,

                    updated_at = CURRENT_TIMESTAMP

                WHERE id = ?

            """, (loan_id,))

        else:

            status = (

                "rejected"

                if action == "reject"

                else "cancelled"

            )


            db.execute("""
                UPDATE loans

                SET status = ?,

                    updated_at = CURRENT_TIMESTAMP

                WHERE id = ?

            """, (
                status,
                loan_id
            ))


    messages = {

        "approve": "Loan approved. The due date has been recorded.",

        "reject": "Loan request rejected.",

        "cancel": "Loan request cancelled.",

        "return": "Return confirmed. The copy is available again."

    }


    flash(messages[action])


    tab = (

        "loans"

        if action == "approve"

        else "history"

    )


    return redirect(
        url_for(
            "routes.borrowing",
            tab=tab
        )
    )

def init_borrowing(blueprint):

    for path in (
        "/borrowing",
        "/borrowing.html"
    ):

        blueprint.add_url_rule(
            path,
            view_func=borrowing
        )


    blueprint.add_url_rule(
        "/borrowing/offer",
        view_func=offer_copy,
        methods=["POST"]
    )


    blueprint.add_url_rule(
        "/borrowing/copies/<int:copy_id>/availability",
        view_func=change_copy,
        methods=["POST"]
    )


    blueprint.add_url_rule(
        "/borrowing/copies/<int:copy_id>/request",
        view_func=request_loan,
        methods=["POST"]
    )


    blueprint.add_url_rule(
        "/borrowing/loans/<int:loan_id>/action",
        view_func=loan_action,
        methods=["POST"]
    )