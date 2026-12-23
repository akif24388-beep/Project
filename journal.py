from flask import (
    abort,
    redirect,
    render_template,
    request,
    url_for
)

from db import get_db
from utils import normalize_query, exclude_record


def get_articles(q="", category="", limit=30):

    return get_db().execute("""
        SELECT *
        FROM journal_articles

        WHERE is_published = 1

          AND (? = '' OR category = ?)

          AND (
              instr(lower(title), lower(?)) > 0
              OR instr(lower(summary), lower(?)) > 0
              OR instr(lower(author_name), lower(?)) > 0
          )

        ORDER BY
            (title = ? COLLATE NOCASE) DESC,
            published_at DESC,
            id DESC

        LIMIT ?

    """, (
        category,
        category,
        q,
        q,
        q,
        q,
        limit
    )).fetchall()


def journal_index():

    db = get_db()

    q = normalize_query(request.args.get("q", ""))
    category = request.args.get("category", "")


    categories = [

        row["category"]

        for row in db.execute("""
            SELECT DISTINCT category
            FROM journal_articles
            WHERE is_published = 1
            ORDER BY category
        """).fetchall()

    ]


    if category not in categories:
        category = ""


    articles = get_articles(q, category)

    featured = None

    if not q and not category:

        featured = db.execute("""
            SELECT *
            FROM journal_articles
            WHERE is_published = 1

            ORDER BY
                is_featured DESC,
                published_at DESC,
                id DESC

            LIMIT 1

        """).fetchone()


        if featured:
         articles = exclude_record(
         articles,
         featured["id"]
    )


    return render_template(
        "journal.html",
        articles=articles,
        featured=featured,
        categories=categories,
        q=q,
        category=category
    )


def article_page(slug=None):

    db = get_db()

    if slug is None:

        article = db.execute("""
            SELECT slug
            FROM journal_articles

            WHERE is_published = 1

            ORDER BY
                is_featured DESC,
                published_at DESC,
                id DESC

            LIMIT 1

        """).fetchone()


        if article is None:

            return redirect(
                url_for("routes.journal")
            )


        return redirect(
            url_for(
                "routes.article_detail",
                slug=article["slug"]
            )
        )

    article = db.execute("""
        SELECT *
        FROM journal_articles

        WHERE slug = ?
        AND is_published = 1

    """, (slug,)).fetchone()


    if article is None:
        abort(404)

    related = db.execute("""
        SELECT
            id,
            slug,
            title,
            category,
            summary,
            image_url

        FROM journal_articles

        WHERE is_published = 1
          AND id <> ?

        ORDER BY
            (category = ?) DESC,
            published_at DESC,
            id DESC

        LIMIT 3

    """, (
        article["id"],
        article["category"]
    )).fetchall()


    return render_template(
        "article_detail.html",
        article=article,
        related=related
    )