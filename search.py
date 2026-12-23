from flask import render_template, request, url_for
from db import get_db
from catalogue import BOOK_SELECT
from journal import get_articles
from utils import (
    normalize_query,
    join_metadata,
    prioritize_exact_matches
)


CATEGORIES = {
    "all": "All results",
    "book": "Books",
    "author": "Authors",
    "member": "Members",
    "list": "Reading lists",
    "article": "Journal articles"
}


def search_results():

    db = get_db()

    q = normalize_query(request.args.get("q", ""))
    category = request.args.get("type", "all")

    if category not in CATEGORIES:
        category = "all"

    results = []

    def add_result(kind, title, description, href, image=None):

        results.append({
            "kind": kind,
            "title": title,
            "description": description,
            "href": href,
            "image": image
        })

    if q:



        if category in ("all", "book"):

            books = db.execute(BOOK_SELECT + """
                WHERE instr(lower(b.title), lower(?)) > 0
                   OR EXISTS (
                       SELECT 1
                       FROM book_authors ba
                       JOIN authors a ON a.id = ba.author_id
                       WHERE ba.book_id = b.id
                       AND instr(lower(a.name), lower(?)) > 0
                   )
                ORDER BY
                    (b.title = ? COLLATE NOCASE) DESC,
                    b.title COLLATE NOCASE,
                    b.id
                LIMIT 30
            """, (q, q, q)).fetchall()

            for book in books:

                description = join_metadata(
    book["author_names"],
    book["publication_year"],
    book["genre_names"]
)

                add_result(
                    "book",
                    book["title"],
                    description,
                    url_for(
                        "routes.book_detail",
                        slug=book["slug"]
                    ),
                    book["cover_url"]
                )



        if category in ("all", "author"):

            authors = db.execute("""
                SELECT
                    id,
                    name,
                    country,
                    occupation,
                    photo_url
                FROM authors
                WHERE instr(lower(name), lower(?)) > 0
                ORDER BY
                    (name = ? COLLATE NOCASE) DESC,
                    name COLLATE NOCASE,
                    id
                LIMIT 30
            """, (q, q)).fetchall()

            for author in authors:

                description = join_metadata(
    author["country"],
    author["occupation"]
)

                add_result(
                    "author",
                    author["name"],
                    description,
                    url_for(
                        "routes.author",
                        author_id=author["id"]
                    ),
                    author["photo_url"]
                )


        if category in ("all", "member"):

            username_query = (
                q[1:] if q.startswith("@") else q
            )

            members = db.execute("""
                SELECT
                    username,
                    name,
                    avatar_url
                FROM users
                WHERE instr(lower(name), lower(?)) > 0
                   OR (
                       ? <> ''
                       AND instr(lower(username), lower(?)) > 0
                   )
                ORDER BY
                    (username = ? COLLATE NOCASE) DESC,
                    name COLLATE NOCASE,
                    username
                LIMIT 30
            """, (
                q,
                username_query,
                username_query,
                username_query
            )).fetchall()

            for member in members:

                add_result(
                    "member",
                    member["name"],
                    "@" + member["username"],
                    url_for(
                        "routes.member_profile",
                        username=member["username"]
                    ),
                    member["avatar_url"]
                )


        if category in ("all", "list"):

            lists = db.execute("""
                SELECT
                    l.id,
                    l.title,
                    u.username,
                    (
                        SELECT COUNT(*)
                        FROM reading_list_books lb
                        WHERE lb.list_id = l.id
                    ) AS book_count
                FROM reading_lists l
                JOIN users u ON u.id = l.user_id
                WHERE l.is_public = 1
                  AND instr(lower(l.title), lower(?)) > 0
                ORDER BY
                    (l.title = ? COLLATE NOCASE) DESC,
                    l.title COLLATE NOCASE,
                    l.id
                LIMIT 30
            """, (q, q)).fetchall()

            for item in lists:

                description = (
                    "@" + item["username"]
                    + " · "
                    + str(item["book_count"])
                    + " books"
                )

                add_result(
                    "list",
                    item["title"],
                    description,
                    url_for(
                        "routes.list_detail",
                        list_id=item["id"]
                    )
                )


        if category in ("all", "article"):

            for article in get_articles(q=q):

                add_result(
                    "article",
                    article["title"],
                    article["category"]
                    + " · "
                    + article["author_name"],
                    url_for(
                        "routes.article_detail",
                        slug=article["slug"]
                    ),
                    article["image_url"]
                )
        results = prioritize_exact_matches(results, q)

    return render_template(
        "search.html",
        q=q,
        category=category,
        categories=CATEGORIES,
        results=results
    )