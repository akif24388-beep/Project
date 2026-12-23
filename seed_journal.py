from app import app
from db import get_db


ARTICLES = [

    (
        "a-season-for-stories",

        "A season for stories",

        "Reading lists",

        "From winter adventures to timeless favourites, "
        "make room for books that bring warmth to cold nights.",

        """Winter is an invitation to slow down. A familiar story can feel like visiting an old friend, while a new adventure offers a welcome change of scenery.

Try The Hobbit for its journey into the unknown, The Little Prince for a reflective evening, or Pride and Prejudice for lively dialogue and memorable characters.

You do not need an ambitious reading goal. Choose a story you genuinely want to open, make yourself comfortable, and enjoy the pages at your own pace.""",

        1
    ),

    (
        "why-fictional-worlds-matter",

        "Why fictional worlds matter",

        "Essays",

        "What imagined landscapes teach us about curiosity and imagination.",

        """Fictional worlds are not merely an escape. They offer a space to ask questions that ordinary experience may never put before us.

Reading a story set somewhere unfamiliar can encourage us to examine the assumptions we bring to our own lives. The joy is in discovering which ideas stay with us after the final page.""",

        0
    ),

    (
        "the-enduring-jane-austen",

        "The enduring Jane Austen",

        "Author spotlight",

        "A celebration of sharp observation, social comedy and storytelling.",

        """Austen's stories invite us to pay attention to what people say, what they leave unsaid, and the distance between the two.

Her novels remain rewarding because their humor and their concern with judgment, affection and social expectations feel recognizably human.""",

        0
    ),

    (
        "keeping-a-reading-journal",

        "The joy of keeping a reading journal",

        "Book culture",

        "Recording your thoughts can make every chapter a little more memorable.",

        """A reading journal need not be elaborate. Start with a title, a date, and one thought that remains with you.

Over time, your notes become a personal map of your changing interests, favourite passages and discoveries.""",

        0
    )
]


def seed_journal():

    with app.app_context():

        db = get_db()

        with db:

            db.executemany("""
                INSERT INTO journal_articles (
                    slug,
                    title,
                    category,
                    summary,
                    body,
                    is_featured,
                    is_published
                )

                VALUES (?, ?, ?, ?, ?, ?, 1)

                ON CONFLICT(slug) DO NOTHING

            """, ARTICLES)

        print("Sample journal articles are ready.")


if __name__ == "__main__":

    seed_journal()