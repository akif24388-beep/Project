import sqlite3

from flask import current_app, g


def get_db():

    if "db" not in g:

        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )

        g.db.row_factory = sqlite3.Row

        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):

    db = g.pop("db", None)

    if db is not None:

        db.close()


def init_db():

    db = get_db()

    with db:

        db.execute("BEGIN")

        db.execute("""

            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL
                    CHECK (length(trim(name)) BETWEEN 1 AND 80),

                username TEXT NOT NULL COLLATE NOCASE UNIQUE
                    CHECK (
                        length(username) BETWEEN 3 AND 24
                        AND username NOT GLOB '*[^A-Za-z0-9_]*'
                    ),

                email TEXT NOT NULL COLLATE NOCASE UNIQUE
                    CHECK (length(email) BETWEEN 3 AND 254),

                password TEXT NOT NULL,

                bio TEXT NOT NULL DEFAULT ''
                    CHECK (length(bio) <= 1000),

                avatar_url TEXT,

                role TEXT NOT NULL DEFAULT 'member'
                    CHECK (role IN ('member', 'admin')),

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS genres (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL COLLATE NOCASE UNIQUE
                    CHECK (length(trim(name)) BETWEEN 1 AND 80),

                description TEXT

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS authors (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL
                    CHECK (length(trim(name)) BETWEEN 1 AND 200),

                slug TEXT NOT NULL COLLATE NOCASE UNIQUE
                    CHECK (length(trim(slug)) BETWEEN 1 AND 200),

                biography TEXT,

                birth_date TEXT,

                death_date TEXT,

                country TEXT,

                language TEXT,

                occupation TEXT,

                photo_url TEXT,

                CHECK (
                    birth_date IS NULL
                    OR death_date IS NULL
                    OR death_date >= birth_date
                )

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS books (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL
                    CHECK (length(trim(title)) BETWEEN 1 AND 300),

                slug TEXT NOT NULL COLLATE NOCASE UNIQUE
                    CHECK (length(trim(slug)) BETWEEN 1 AND 200),

                description TEXT,

                publication_year INTEGER
                    CHECK (publication_year BETWEEN 1 AND 9999),

                original_language TEXT,

                cover_url TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS book_authors (

                book_id INTEGER NOT NULL,

                author_id INTEGER NOT NULL,

                author_order INTEGER NOT NULL DEFAULT 1
                    CHECK (author_order > 0),

                PRIMARY KEY (book_id, author_id),

                UNIQUE (book_id, author_order),

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (author_id)
                    REFERENCES authors(id)
                    ON DELETE CASCADE

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS book_genres (

                book_id INTEGER NOT NULL,

                genre_id INTEGER NOT NULL,

                PRIMARY KEY (book_id, genre_id),

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (genre_id)
                    REFERENCES genres(id)
                    ON DELETE CASCADE

            )

        """)

        db.execute("""

            CREATE TABLE IF NOT EXISTS book_editions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                book_id INTEGER NOT NULL,

                isbn13 TEXT UNIQUE
                    CHECK (
                        isbn13 IS NULL
                        OR (
                            length(isbn13) = 13
                            AND isbn13 NOT GLOB '*[^0-9]*'
                        )
                    ),

                publisher TEXT,

                publication_year INTEGER
                    CHECK (publication_year BETWEEN 1 AND 9999),

                language TEXT NOT NULL
                    CHECK (length(trim(language)) > 0),

                pages INTEGER
                    CHECK (pages > 0),

                format TEXT NOT NULL DEFAULT 'paperback'
                    CHECK (
                        format IN (
                            'paperback',
                            'hardcover',
                            'ebook',
                            'audiobook'
                        )
                    ),

                cover_url TEXT,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE

            )

        """)

        columns = {

            row["name"]

            for row in db.execute(
                "PRAGMA table_info(users)"
            ).fetchall()

        }

        if "favourite_genre_id" not in columns:

            db.execute("""

                ALTER TABLE users

                ADD COLUMN favourite_genre_id INTEGER

                    REFERENCES genres(id)

                    ON DELETE SET NULL

            """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_books_title

            ON books(title)

        """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_books_year

            ON books(publication_year)

        """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_authors_name

            ON authors(name)

        """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_book_authors_author

            ON book_authors(author_id)

        """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_book_genres_genre

            ON book_genres(genre_id)

        """)

        db.execute("""

            CREATE INDEX IF NOT EXISTS ix_book_editions_book

            ON book_editions(book_id)

        """)      

        db.execute("""
            CREATE TABLE IF NOT EXISTS user_books (

                user_id INTEGER NOT NULL,

                book_id INTEGER NOT NULL,

                status TEXT CHECK (
                    status IN (
                        'want_to_read',
                        'reading',
                        'read'
                    )
                ),

                is_favourite INTEGER NOT NULL DEFAULT 0
                    CHECK (is_favourite IN (0, 1)),

                rating INTEGER CHECK (
                    typeof(rating) = 'integer'
                    AND rating BETWEEN 1 AND 5
                    OR rating IS NULL
                ),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (user_id, book_id),

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE

            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reviews (

                user_id INTEGER NOT NULL,

                book_id INTEGER NOT NULL,

                body TEXT NOT NULL
                    CHECK (
                        length(trim(body))
                        BETWEEN 1 AND 2000
                    ),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (user_id, book_id),

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE

            )
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_user_books_book
            ON user_books(book_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_reviews_book
            ON reviews(book_id, updated_at)
        """)

                # Phase 6: Member following relationships

        db.execute("""
            CREATE TABLE IF NOT EXISTS follows (

                follower_id INTEGER NOT NULL,

                followed_id INTEGER NOT NULL,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (
                    follower_id,
                    followed_id
                ),

                CHECK (
                    follower_id <> followed_id
                ),

                FOREIGN KEY (follower_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (followed_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

            )
        """)


        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_follows_followed
            ON follows(followed_id)
        """)

                # Phase 7: Reading lists

        db.execute("""
            CREATE TABLE IF NOT EXISTS reading_lists (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                title TEXT NOT NULL
                    CHECK (
                        length(trim(title))
                        BETWEEN 1 AND 80
                    ),

                description TEXT NOT NULL DEFAULT ''
                    CHECK (length(description) <= 300),

                is_public INTEGER NOT NULL DEFAULT 1
                    CHECK (is_public IN (0, 1)),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reading_list_books (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                list_id INTEGER NOT NULL,

                book_id INTEGER NOT NULL,

                added_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (list_id, book_id),

                FOREIGN KEY (list_id)
                    REFERENCES reading_lists(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE

            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reading_list_likes (

                list_id INTEGER NOT NULL,

                user_id INTEGER NOT NULL,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (list_id, user_id),

                FOREIGN KEY (list_id)
                    REFERENCES reading_lists(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

            )
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_lists_user
            ON reading_lists(user_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_list_books_book
            ON reading_list_books(book_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_list_likes_user
            ON reading_list_likes(user_id)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS book_copies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                edition_id INTEGER NOT NULL,

                owner_id INTEGER NOT NULL,

                condition TEXT NOT NULL
                    CHECK (
                        condition IN (
                            'like_new',
                            'very_good',
                            'good',
                            'fair'
                        )
                    ),

                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (edition_id)
                    REFERENCES book_editions(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (owner_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                copy_id INTEGER NOT NULL,

                borrower_id INTEGER NOT NULL,

                duration_days INTEGER NOT NULL
                    CHECK (duration_days IN (7, 14, 21)),

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (
                        status IN (
                            'pending',
                            'borrowed',
                            'returned',
                            'cancelled',
                            'rejected'
                        )
                    ),

                requested_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                borrowed_at TEXT,

                due_date TEXT,

                returned_at TEXT,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                CHECK (
                    (
                        status IN (
                            'pending',
                            'cancelled',
                            'rejected'
                        )
                        AND borrowed_at IS NULL
                        AND due_date IS NULL
                        AND returned_at IS NULL
                    )
                    OR
                    (
                        status = 'borrowed'
                        AND borrowed_at IS NOT NULL
                        AND due_date IS NOT NULL
                        AND returned_at IS NULL
                    )
                    OR
                    (
                        status = 'returned'
                        AND borrowed_at IS NOT NULL
                        AND due_date IS NOT NULL
                        AND returned_at IS NOT NULL
                    )
                ),

                FOREIGN KEY (copy_id)
                    REFERENCES book_copies(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (borrower_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS ux_loans_active_copy
            ON loans(copy_id)
            WHERE status IN ('pending', 'borrowed')
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_copies_owner
            ON book_copies(owner_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_copies_edition
            ON book_copies(edition_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_loans_borrower
            ON loans(borrower_id)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS journal_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                slug TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                title TEXT NOT NULL
                    CHECK (
                        length(trim(title)) BETWEEN 1 AND 200
                    ),

                category TEXT NOT NULL,

                summary TEXT NOT NULL,

                body TEXT NOT NULL,

                author_name TEXT NOT NULL
                    DEFAULT 'Booksd Editorial',

                image_url TEXT,

                is_published INTEGER NOT NULL DEFAULT 0
                    CHECK (is_published IN (0, 1)),

                is_featured INTEGER NOT NULL DEFAULT 0
                    CHECK (is_featured IN (0, 1)),

                published_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            )
        """)


        db.execute("""
            CREATE INDEX IF NOT EXISTS ix_journal_published
            ON journal_articles(is_published, published_at)
        """)