import sys

from app import app
from db import get_db


def make_admin(username):

    with app.app_context():

        db = get_db()


        with db:

            result = db.execute("""

                UPDATE users

                SET role = 'admin',
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ? COLLATE NOCASE

            """, (username,))


        if result.rowcount == 0:

            print(
                "User not found. "
                "Register the account first."
            )

            return 1


        print(
            "Administrator role assigned to " + username
        )

        return 0


if __name__ == "__main__":


    if len(sys.argv) != 2:

        print(
            "Usage: python make_admin.py YOUR_USERNAME"
        )

        sys.exit(1)


    sys.exit(
        make_admin(sys.argv[1])
    )