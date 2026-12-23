import os
import secrets
from datetime import timedelta
from pathlib import Path
from flask import Flask, render_template
from werkzeug.exceptions import HTTPException
from db import init_db, close_db
from routes import routes


def local_secret_key(root):

    path = Path(root) / ".secret_key"

    if not path.exists():

        try:

            fd = os.open(
                path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600
            )

            with os.fdopen(
                fd,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(secrets.token_hex(32))

        except FileExistsError:

            pass


    key = path.read_text(
        encoding="utf-8"
    ).strip()


    if not key:

        raise RuntimeError(
            "The .secret_key file is empty."
        )


    return key

def create_app(test_config=None):

    app = Flask(__name__)

    app.config.update(

        DATABASE=os.environ.get(
            "BOOKSD_DATABASE",
            str(Path(app.root_path) / "booksd.db")
        ),

        SECRET_KEY=os.environ.get("BOOKSD_SECRET_KEY"),

        SESSION_COOKIE_HTTPONLY=True,

        SESSION_COOKIE_SAMESITE="Lax",

        PERMANENT_SESSION_LIFETIME=timedelta(days=7),

        MAX_CONTENT_LENGTH=256 * 1024

    )

    if test_config is not None:

        app.config.update(test_config)


    if not app.config["SECRET_KEY"]:

        app.config["SECRET_KEY"] = local_secret_key(
            app.root_path
        )


    app.register_blueprint(routes)


    app.teardown_appcontext(close_db)


    @app.errorhandler(HTTPException)
    def show_error(error):

        response = error.get_response()

        response.set_data(

            render_template(
                "error.html",
                code=error.code,
                title=error.name,
                message=error.description
            )

        )

        response.content_type = "text/html; charset=utf-8"

        return response


    with app.app_context():

        init_db()


    return app

app = create_app()


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )