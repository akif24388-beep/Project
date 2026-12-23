from app import app

from db import get_db


GENRES = [
    "Classic",
    "Science fiction",
    "Dystopian",
    "Fantasy",
    "Adventure",
    "Romance",
    "Gothic fiction"
]

AUTHORS = [

    (
        "frank-herbert",
        "Frank Herbert",
        "Author of Dune.",
        None,
        None,
        None,
        "English"
    ),

    (
        "george-orwell",
        "George Orwell",
        "Author of 1984.",
        None,
        None,
        None,
        "English"
    ),

    (
        "jane-austen",
        "Jane Austen",
        "English novelist known for wit, social observation "
        "and stories about relationships.",
        "1775-12-16",
        "1817-07-18",
        "England",
        "English"
    ),

    (
        "j-r-r-tolkien",
        "J. R. R. Tolkien",
        "Author of The Hobbit.",
        None,
        None,
        None,
        "English"
    ),

    (
        "suzanne-collins",
        "Suzanne Collins",
        "Author of The Hunger Games.",
        None,
        None,
        None,
        "English"
    ),

    (
        "mary-shelley",
        "Mary Shelley",
        "Author of Frankenstein.",
        None,
        None,
        None,
        "English"
    ),

    (
        "alexandre-dumas",
        "Alexandre Dumas",
        "Author of The Count of Monte Cristo.",
        None,
        None,
        None,
        "French"
    ),

    (
        "antoine-de-saint-exupery",
        "Antoine de Saint-Exupéry",
        "Author of The Little Prince.",
        None,
        None,
        None,
        "French"
    )

]

BOOKS = [

    (
        "dune",
        "Dune",
        1965,
        "English",
        "frank-herbert",
        ["Science fiction"],
        "An epic story of power and survival on a desert planet."
    ),

    (
        "1984",
        "1984",
        1949,
        "English",
        "george-orwell",
        ["Classic", "Dystopian"],
        "A novel about control, truth and individual freedom."
    ),

    (
        "pride-and-prejudice",
        "Pride and Prejudice",
        1813,
        "English",
        "jane-austen",
        ["Classic", "Romance"],
        "A story of first impressions, family and unexpected affection."
    ),

    (
        "the-hobbit",
        "The Hobbit",
        1937,
        "English",
        "j-r-r-tolkien",
        ["Fantasy", "Adventure"],
        "An unexpected journey into a world of adventure."
    ),

    (
        "the-hunger-games",
        "The Hunger Games",
        2008,
        "English",
        "suzanne-collins",
        ["Dystopian", "Adventure"],
        "A story of survival and resistance in a divided society."
    ),

    (
        "frankenstein",
        "Frankenstein",
        1818,
        "English",
        "mary-shelley",
        ["Classic", "Gothic fiction", "Science fiction"],
        "A tale of creation, responsibility and isolation."
    ),

    (
        "the-count-of-monte-cristo",
        "The Count of Monte Cristo",
        1844,
        "French",
        "alexandre-dumas",
        ["Classic", "Adventure"],
        "A story of betrayal, perseverance and revenge."
    ),

    (
        "the-little-prince",
        "The Little Prince",
        1943,
        "French",
        "antoine-de-saint-exupery",
        ["Classic", "Fantasy"],
        "A fable about friendship and wonder."
    ),

    (
        "sense-and-sensibility",
        "Sense and Sensibility",
        1811,
        "English",
        "jane-austen",
        ["Classic", "Romance"],
        "Two sisters navigate love, family and social expectations."
    ),

    (
        "mansfield-park",
        "Mansfield Park",
        1814,
        "English",
        "jane-austen",
        ["Classic"],
        "A novel about family, judgment and personal principles."
    ),

    (
        "emma",
        "Emma",
        1815,
        "English",
        "jane-austen",
        ["Classic", "Romance"],
        "A story about matchmaking and self-discovery."
    )

]

def seed_catalogue():

    with app.app_context():

        db = get_db()

        with db:

            for genre in GENRES:

                db.execute("""

                    INSERT INTO genres (name)

                    VALUES (?)

                    ON CONFLICT(name) DO NOTHING

                """, (genre,))

            for author in AUTHORS:

                db.execute("""

                    INSERT INTO authors (

                        slug,
                        name,
                        biography,
                        birth_date,
                        death_date,
                        country,
                        language,
                        occupation

                    )

                    VALUES (?, ?, ?, ?, ?, ?, ?, 'Writer')

                    ON CONFLICT(slug) DO NOTHING

                """, author)
            for (
                slug,
                title,
                year,
                language,
                author_slug,
                genres,
                description
            ) in BOOKS:

                result = db.execute("""

                    INSERT INTO books (

                        slug,

                        title,

                        publication_year,

                        original_language,

                        description

                    )

                    VALUES (?, ?, ?, ?, ?)

                    ON CONFLICT(slug) DO NOTHING

                """, (

                    slug,

                    title,

                    year,

                    language,

                    description

                ))
                if result.rowcount == 0:

                    continue


                book_id = result.lastrowid

                author_id = db.execute("""

                    SELECT id

                    FROM authors

                    WHERE slug = ?

                """, (author_slug,)).fetchone()["id"]


                db.execute("""

                    INSERT INTO book_authors (

                        book_id,

                        author_id,

                        author_order

                    )

                    VALUES (?, ?, 1)

                """, (

                    book_id,

                    author_id

                ))

                for genre in genres:

                    genre_id = db.execute("""

                        SELECT id

                        FROM genres

                        WHERE name = ?

                    """, (genre,)).fetchone()["id"]


                    db.execute("""

                        INSERT INTO book_genres (

                            book_id,

                            genre_id

                        )

                        VALUES (?, ?)

                    """, (

                        book_id,

                        genre_id

                    ))


                db.execute("""

                    INSERT INTO book_editions (

                        book_id,

                        language,

                        format

                    )

                    VALUES (?, 'English', 'paperback')

                """, (book_id,))

        print("Catalogue records are ready.")

        for table in (

            "genres",

            "authors",

            "books",

            "book_authors",

            "book_genres",

            "book_editions"

        ):

            count = db.execute(

                f"SELECT COUNT(*) FROM {table}"

            ).fetchone()[0]

            print(f"{table}: {count}")


if __name__ == "__main__":

    seed_catalogue()