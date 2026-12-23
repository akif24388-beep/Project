from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
CSS = ROOT / "static" / "css"
BACKUP = ROOT / "catalogue_template_backup"


CARD = """
{% macro book_card(book) %}

<article class="catalogue-card">

    <a href="{{ url_for('routes.book_detail', slug=book.slug) }}">

        <div class="catalogue-cover">

            <small>
                {{ book.author_names or 'Unknown author' }}
            </small>

            <strong>{{ book.title }}</strong>

            <small>{{ book.publication_year or '' }}</small>

            {% if book.cover_url %}
                <img src="{{ book.cover_url }}"
                     alt="Cover of {{ book.title }}"
                     loading="lazy"
                     onerror="this.hidden=true">
            {% endif %}

        </div>

        <h3>{{ book.title }}</h3>

    </a>

    <p>
        {{ book.author_names or 'Unknown author' }}

        {% if book.publication_year %}
            · {{ book.publication_year }}
        {% endif %}
    </p>

    {% if book.genre_names %}
        <p>{{ book.genre_names }}</p>
    {% endif %}

</article>

{% endmacro %}
"""


STYLES = """
.catalogue-section {
    padding-top: 35px;
    padding-bottom: 35px;
}

.catalogue-heading {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    flex-wrap: wrap;
    border-bottom: 1px solid #ffffff24;
    padding-bottom: 12px;
    margin-bottom: 20px;
}

.catalogue-heading h2 {
    font: 500 26px Georgia, serif;
    margin: 0;
}

.catalogue-heading a {
    color: #e6b76e;
    font-size: 14px;
}

.catalogue-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 24px 18px;
}

.catalogue-card {
    min-width: 0;
}

.catalogue-card a {
    color: inherit;
    text-decoration: none;
}

.catalogue-cover {
    position: relative;
    aspect-ratio: 2 / 3;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    text-align: center;
    gap: 8px;
    padding: 15px 10px;
    border: 1px solid #ffffff3a;
    border-radius: 5px 10px 10px 5px;
    background: linear-gradient(145deg, #667d63, #263e34);
    box-shadow: inset 5px 0 8px #0004, 0 6px 12px #0003;
    color: #fff1d6;
}

.catalogue-card:nth-child(4n+2) .catalogue-cover {
    background: linear-gradient(145deg, #9a7364, #54353c);
}

.catalogue-card:nth-child(4n+3) .catalogue-cover {
    background: linear-gradient(145deg, #688693, #273a4d);
}

.catalogue-card:nth-child(4n+4) .catalogue-cover {
    background: linear-gradient(145deg, #9e7f4b, #534027);
}

.catalogue-cover strong {
    font: 500 clamp(15px, 2vw, 30px)/1.15 Georgia, serif;
    overflow-wrap: anywhere;
    display: -webkit-box;
    -webkit-line-clamp: 4;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.catalogue-cover small {
    font-size: 10px;
    letter-spacing: .04em;
    overflow-wrap: anywhere;
    overflow: hidden;
    max-height: 3em;
}

.catalogue-cover img,
.hero .cover img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.catalogue-cover:hover {
    border-color: #e6b76e;
}

.catalogue-card h3 {
    font-size: 15px;
    margin: 9px 0 4px;
    overflow-wrap: anywhere;
}

.catalogue-card p {
    color: var(--muted, #b9c6c1);
    font-size: 12px;
    margin: 3px 0;
}

.catalogue-empty {
    grid-column: 1 / -1;
    color: var(--muted, #b9c6c1);
    padding: 20px 0;
}

.catalogue-reset {
    display: inline-flex;
    align-items: center;
}

.biography {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.byline a {
    color: #e6b76e;
    text-decoration: underline;
}

[hidden] {
    display: none !important;
}

@media (max-width: 850px) {
    .catalogue-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
}

@media (max-width: 580px) {
    .catalogue-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 20px 12px;
    }
}
"""


MOBILE = """
<script>

const menu = document.getElementById("menu");

if (menu) {

    const nav = document.getElementById(
        menu.getAttribute("aria-controls")
    );

    if (nav) {

        menu.addEventListener("click", () => {

            menu.setAttribute(
                "aria-expanded",
                String(nav.classList.toggle("open"))
            );

        });

    }

}

</script>

</body>
</html>
"""


# Books page content
BOOKS = """
{% from "_book_card.html" import book_card %}

<main class="container">

    <h1>Discover your next book.</h1>

    <p class="intro">
        Browse books in the Booksd library.
    </p>

    <form class="filters"
          method="get"
          action="{{ url_for('routes.book') }}">

        <div class="field search">

            <label for="q">Title or author</label>

            <input type="search"
                   id="q"
                   name="q"
                   value="{{ q }}"
                   maxlength="100"
                   placeholder="Find a book...">

        </div>

        <div class="field">

            <label for="genre">Genre</label>

            <select id="genre" name="genre">

                <option value="">All genres</option>

                {% for genre in genres %}

                    <option value="{{ genre.id }}"
                        {% if genre_id == genre.id %}
                            selected
                        {% endif %}>

                        {{ genre.name }}

                    </option>

                {% endfor %}

            </select>

        </div>

        <div class="field">

            <label for="year">Publication year</label>

            <select id="year" name="year">

                <option value="">All years</option>

                {% for value, label in [
                    ('classic', 'Before 1900'),
                    ('modern', '1900–1999'),
                    ('recent', '2000 and later')
                ] %}

                    <option value="{{ value }}"
                        {% if year == value %}
                            selected
                        {% endif %}>

                        {{ label }}

                    </option>

                {% endfor %}

            </select>

        </div>

        <div class="field">

            <label for="sort">Sort by</label>

            <select id="sort" name="sort">

                {% for value, label in [
                    ('added', 'Recently added'),
                    ('newest', 'Newest published'),
                    ('oldest', 'Oldest published'),
                    ('title', 'Title A–Z')
                ] %}

                    <option value="{{ value }}"
                        {% if sort == value %}
                            selected
                        {% endif %}>

                        {{ label }}

                    </option>

                {% endfor %}

            </select>

        </div>

        <button class="secondary" type="submit">
            Apply filters
        </button>

        <a class="secondary catalogue-reset"
           href="{{ url_for('routes.book') }}">
            Reset
        </a>

    </form>

    <div class="section-heading">

        <h2>Book catalogue</h2>

        <span id="count">
            {{ books|length }} books found
        </span>

    </div>

    <section class="catalogue-grid">

        {% for book in books %}

            {{ book_card(book) }}

        {% else %}

            <p class="catalogue-empty">
                No books match your search.
            </p>

        {% endfor %}

    </section>

</main>
""" + MOBILE


# Individual book page content
DETAIL = """
<main class="wrap">

    <div class="breadcrumb">

        <a href="{{ url_for('routes.book') }}">Books</a>

        / {{ book.title }}

    </div>

    <section class="hero">

        <div class="cover">

            <div class="cover-fallback">

                <small>
                    {{ authors|map(attribute='name')|join(', ')
                       or 'Unknown author' }}
                </small>

                <b>{{ book.title }}</b>

                <small>{{ book.publication_year or '' }}</small>

            </div>

            {% if book.cover_url %}

                <img src="{{ book.cover_url }}"
                     alt="Cover of {{ book.title }}"
                     onerror="this.hidden=true">

            {% endif %}

        </div>

        <div>

            <h1>{{ book.title }}</h1>

            <p class="byline">

                By

                {% for author in authors %}

                    <a href="{{ url_for(
                        'routes.author',
                        author_id=author.id
                    ) }}">

                        {{ author.name }}

                    </a>

                    {% if not loop.last %}, {% endif %}

                {% else %}

                    Unknown author

                {% endfor %}

            </p>

            <p class="meta">

                {{ book.publication_year or 'Unknown year' }}

                ·

                {{ book.original_language or 'Unknown language' }}

            </p>

            <div class="tags">

                {% for genre in genres %}

                    <a class="tag"
                       href="{{ url_for(
                           'routes.book',
                           genre=genre.id
                       ) }}">

                        {{ genre.name }}

                    </a>

                {% endfor %}

            </div>

            <p class="description">

                {{ book.description or 'No description available.' }}

            </p>

        </div>

    </section>

    <div class="section-nav">

        <a href="#authors">Authors</a>

        <a href="#editions">Editions</a>

    </div>

    <div class="layout">

        <div>

            <section class="panel" id="authors">

                <h2>About the authors</h2>

                {% for author in authors %}

                    <div class="author">

                        <h3>

                            <a href="{{ url_for(
                                'routes.author',
                                author_id=author.id
                            ) }}">

                                {{ author.name }} →

                            </a>

                        </h3>

                        <p>
                            {{ author.biography
                               or 'No biography available.' }}
                        </p>

                    </div>

                {% else %}

                    <p class="empty">No authors recorded.</p>

                {% endfor %}

            </section>

            <section class="panel" id="editions">

                <h2>Editions ({{ editions|length }})</h2>

                {% for edition in editions %}

                    <div class="edition">

                        <div>

                            <h3>
                                {{ edition.publisher
                                   or 'Publisher not recorded' }}
                            </h3>

                            <p>

                                {{ edition.language }} ·
                                {{ edition.publication_year
                                   or 'Unknown year' }}

                                {% if edition.pages %}

                                    · {{ edition.pages }} pages

                                {% endif %}

                            </p>

                            {% if edition.isbn13 %}

                                <p>ISBN: {{ edition.isbn13 }}</p>

                            {% endif %}

                        </div>

                        <span class="format">

                            {{ edition.format|capitalize }}

                        </span>

                    </div>

                {% else %}

                    <p class="empty">No editions recorded.</p>

                {% endfor %}

            </section>

        </div>

        <aside class="sidebar">

            <div class="panel">

                <h2>Reading activity</h2>

                <p class="muted">
                    Reading status, ratings and reviews
                    are not available yet.
                </p>

                {% if not current_user %}

                    <a class="btn"
                       href="{{ url_for('routes.login') }}">

                        Sign in

                    </a>

                {% endif %}

            </div>

            <div class="panel">

                <h2>Borrowing</h2>

                <p class="muted">
                    Online borrowing is not available yet.
                </p>

            </div>

        </aside>

    </div>

</main>

</body>
</html>
"""


# Author profile content
AUTHOR = """
{% from "_book_card.html" import book_card %}

<main class="container">

    <p class="breadcrumb">

        <a href="{{ url_for('routes.book') }}">Books</a>

        / Authors / {{ author.name }}

    </p>

    <section class="author-hero">

        <figure class="portrait">

            <div class="portrait-frame">

                <span>{{ author.name[0]|upper }}</span>

                {% if author.photo_url %}

                    <img src="{{ author.photo_url }}"
                         alt="{{ author.name }}"
                         onerror="this.hidden=true">

                {% endif %}

            </div>

        </figure>

        <div>

            <h1>{{ author.name }}</h1>

            <p class="author-meta">

                {{ author.occupation or 'Author' }}

                {% if author.country %}

                    · {{ author.country }}

                {% endif %}

            </p>

            <p class="biography">

                {{ author.biography or 'No biography available.' }}

            </p>

            <div class="hero-links">

                <a class="btn" href="#bibliography">

                    {{ books|length }} books

                </a>

            </div>

        </div>

    </section>

    <nav class="author-nav">

        <a href="#bibliography">Books</a>

        <a href="#facts">Author details</a>

    </nav>

    <div class="layout">

        <section class="panel" id="bibliography">

            <h2>Books by {{ author.name }}</h2>

            <p class="section-note">
                Works in the Booksd catalogue
            </p>

            <div class="catalogue-grid">

                {% for book in books %}

                    {{ book_card(book) }}

                {% else %}

                    <p class="catalogue-empty">
                        No books recorded.
                    </p>

                {% endfor %}

            </div>

        </section>

        <aside class="panel" id="facts">

            <h2>Author details</h2>

            <dl class="facts">

                {% for label, value in [

                    ('Born', author.birth_date),
                    ('Died', author.death_date),
                    ('Country', author.country),
                    ('Language', author.language)

                ] %}

                    {% if value %}

                        <div>

                            <dt>{{ label }}</dt>

                            <dd>{{ value }}</dd>

                        </div>

                    {% endif %}

                {% endfor %}

            </dl>

            {% if genres %}

                <h2>Genres</h2>

                <div class="tags">

                    {% for genre in genres %}

                        <a class="tag"
                           href="{{ url_for(
                               'routes.book',
                               genre=genre.id
                           ) }}">

                            {{ genre.name }}

                        </a>

                    {% endfor %}

                </div>

            {% endif %}

        </aside>

    </div>

</main>

<footer>

    <div class="container">

        Booksd · Your reading life

    </div>

</footer>

</body>
</html>
"""


# Additional section for the home page
HOME = """
{% from "_book_card.html" import book_card %}

<section class="container catalogue-section">

    <div class="catalogue-heading">

        <h2>Recently added books</h2>

        <a href="{{ url_for('routes.book') }}">

            Browse all books →

        </a>

    </div>

    <div class="catalogue-grid">

        {% for book in recent_books %}

            {{ book_card(book) }}

        {% else %}

            <p class="catalogue-empty">
                No books have been added yet.
            </p>

        {% endfor %}

    </div>

</section>
"""


def prepare():

    marker = "<!-- catalogue-phase4 -->"

    edits = {}

    for name, start, body in [

        ("books.html", '<main class="container">', BOOKS),

        ("book_detail.html", '<main class="wrap">', DETAIL),

        ("author.html", '<main class="container">', AUTHOR),

        ("booksd.html", None, HOME),

    ]:

        path = TEMPLATES / name

        original = path.read_text(encoding="utf-8")

        if marker in original:
            continue

        if start:

            result = original[:original.index(start)] + body

        else:

            result = original.replace(
                '<section class="features"',
                body + '<section class="features"',
                1
            )

            if result == original:

                raise ValueError(
                    "Home features section not found."
                )

            result = result[
                :result.index("</main>") + len("</main>")
            ] + MOBILE

        if name == "author.html":

            result = result.replace(
                "<title>Jane Austen | Booksd</title>",
                "<title>{{ author.name }} | Booksd</title>"
            )

        if name == "booksd.html":

            result = result.replace(
                'action="/search"',
                'action="{{ url_for(\'routes.find_book\') }}"'
            )

        if name == "book_detail.html":

            result = result.replace(
                "url_for('routes.search')",
                "url_for('routes.find_book')"
            )

        result = result.replace(
            "</head>",
            marker
            + '\n<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'css/catalogue.css\') }}">'
            + "\n</head>",
            1
        )

        edits[path] = result

    BACKUP.mkdir(exist_ok=True)
    CSS.mkdir(parents=True, exist_ok=True)

    for path, result in edits.items():

        backup = BACKUP / path.name

        if not backup.exists():

            shutil.copy2(path, backup)

        path.write_text(
            result,
            encoding="utf-8"
        )

    (TEMPLATES / "_book_card.html").write_text(
        CARD,
        encoding="utf-8"
    )

    (CSS / "catalogue.css").write_text(
        STYLES,
        encoding="utf-8"
    )

    print("Phase 4 templates are ready.")


if __name__ == "__main__":

    prepare()