import re
import secrets
import sqlite3

from functools import wraps

from flask import (

    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for

)

from werkzeug.security import (

    generate_password_hash,
    check_password_hash

)

from db import get_db



def csrf_token():

    if "_csrf_token" not in session:

        session["_csrf_token"] = secrets.token_urlsafe(32)

    return session["_csrf_token"]


def protect_csrf():

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):

        expected = session.get("_csrf_token")

        supplied = request.form.get("_csrf_token", "")

        if not expected or not secrets.compare_digest(

            expected.encode("utf-8"),

            supplied.encode("utf-8")

        ):

            abort(

                400,

                description=(
                    "Invalid form token. "
                    "Reload the page and try again."
                )

            )



def load_logged_in_user():

    user_id = session.get("user_id")

    g.user = None

    if user_id is not None:

        g.user = get_db().execute("""

            SELECT

                id,
                name,
                username,
                email,
                bio,
                avatar_url,
                role

            FROM users

            WHERE id = ?

        """, (user_id,)).fetchone()

        if g.user is None:

            session.clear()



def inject_auth():

    return {

        "current_user": g.user,

        "csrf_token": csrf_token

    }



def login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if g.user is None:

            flash("Please sign in to continue.")

            return redirect(
                url_for("routes.login")
            )

        return view(*args, **kwargs)

    return wrapped_view



def register():


    if g.user is not None:

        return redirect(
            url_for("routes.home")
        )

    values = {

        "name": "",

        "username": "",

        "email": ""

    }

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
            ).strip().lower()

        }

        password = request.form.get("password", "")

        confirmation = request.form.get(
            "password_confirmation", ""
        )


        if not 1 <= len(values["name"]) <= 80:

            error = "Enter a name between 1 and 80 characters."

        elif not re.fullmatch(
            r"[A-Za-z0-9_]{3,24}",
            values["username"]
        ):

            error = (
                "Username must contain 3–24 letters, "
                "numbers or underscores."
            )

        elif len(values["email"]) > 254 or not re.fullmatch(

            r"[^@\s]+@[^@\s]+\.[^@\s]+",

            values["email"]

        ):

            error = "Enter a valid email address."

        elif not 12 <= len(password) <= 128:

            error = (
                "Password must be between "
                "12 and 128 characters."
            )

        elif password != confirmation:

            error = "Passwords do not match."

        if error:

            status = 400

        else:

            db = get_db()

            try:


                with db:

                    db.execute("""

                        INSERT INTO users (

                            name,

                            username,

                            email,

                            password

                        )

                        VALUES (?, ?, ?, ?)

                    """, (

                        values["name"],

                        values["username"],

                        values["email"],

                        generate_password_hash(password)

                    ))

            except sqlite3.IntegrityError:

                error = (
                    "That username or email "
                    "is already registered."
                )

                status = 409

            else:

                flash(
                    "Account created successfully. "
                    "You can now sign in."
                )

                return redirect(
                    url_for("routes.login")
                )

    return render_template(

        "register.html",

        values=values,

        error=error

    ), status



def login():

    if g.user is not None:

        return redirect(
            url_for("routes.home")
        )

    email = ""

    error = None

    status = 200

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user = None

        if (
            0 < len(email) <= 254
            and 0 < len(password) <= 128
        ):

            user = get_db().execute("""

                SELECT id, password

                FROM users

                WHERE email = ?

            """, (email,)).fetchone()


        if user is None or not check_password_hash(

            user["password"],

            password

        ):

            error = "Incorrect email address or password."

            status = 401

        else:


            session.clear()

            session["user_id"] = user["id"]

            session.permanent = (
                request.form.get("remember") == "1"
            )

            return redirect(
                url_for("routes.home")
            )

    return render_template(

        "login.html",

        email=email,

        error=error

    ), status


def logout():

    session.clear()

    return redirect(
        url_for("routes.home")
    )


def init_auth(blueprint):

    blueprint.before_app_request(
        load_logged_in_user
    )

    blueprint.before_app_request(
        protect_csrf
    )

    blueprint.app_context_processor(
        inject_auth
    )

    blueprint.add_url_rule(

        "/register",

        view_func=register,

        methods=["GET", "POST"]

    )

    blueprint.add_url_rule(

        "/register.html",

        view_func=register,

        methods=["GET", "POST"]

    )

    blueprint.add_url_rule(

        "/login",

        view_func=login,

        methods=["GET", "POST"]

    )

    blueprint.add_url_rule(

        "/login.html",

        view_func=login,

        methods=["GET", "POST"]

    )

    blueprint.add_url_rule(

        "/logout",

        view_func=logout,

        methods=["POST"]

    )