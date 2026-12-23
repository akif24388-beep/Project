from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parent

TEMPLATES = ROOT / "templates"

BACKUP = ROOT / "list_template_backup"


COVER = """
{% macro list_cover(book, style) %}

<div class="{{ style }} list-cover">

    <span>{{ book.title }}</span>

    {% if book.cover_url %}

        <img src="{{ book.cover_url }}"
             alt="Cover of {{ book.title }}"
             loading="lazy"
             onerror="this.hidden=true">

    {% endif %}

</div>

{% endmacro %}
"""


# Main Lists page

DIRECTORY = """
{% from "_list_cover.html" import list_cover %}

<section class="hero">

    <div class="container">

        <h1>Every great list begins with a book.</h1>

        <p>
            Collect your favourites and share reading
            lists with the Booksd community.
        </p>

        {% if current_user %}

            <a class="primary" href="#create-list">
                Create a reading list
            </a>

        {% else %}

            <a class="primary"
               href="{{ url_for('routes.login') }}">

                Sign in to create a list

            </a>

        {% endif %}

    </div>

</section>


<main class="container">

    {% for message in get_flashed_messages() %}

        <p class="list-notice" role="status">
            {{ message }}
        </p>

    {% endfor %}


    <!-- Create reading list -->

    {% if current_user %}

        <section class="list-card list-form-panel"
                 id="create-list">

            <h2>Create a reading list</h2>

            <form class="list-form"
                  method="post"
                  action="{{ url_for('routes.create_list') }}">

                <input type="hidden"
                       name="_csrf_token"
                       value="{{ csrf_token() }}">

                <label for="title">List title</label>

                <input id="title"
                       name="title"
                       required
                       maxlength="80"
                       placeholder="My favourite novels">

                <label for="description">
                    Description
                </label>

                <textarea id="description"
                          name="description"
                          rows="3"
                          maxlength="300"></textarea>

                <label for="visibility">
                    Visibility
                </label>

                <select id="visibility"
                        name="is_public">

                    <option value="1">
                        Public
                    </option>

                    <option value="0">
                        Private
                    </option>

                </select>

                <button class="list-button"
                        type="submit">

                    Create list

                </button>

            </form>

        </section>

    {% endif %}


    <!-- Search and filter lists -->

    <div class="toolbar">

        <h2>{{ lists|length }} reading lists</h2>

        <form class="tools"
              method="get"
              action="{{ url_for('routes.list') }}">

            <input id="search"
                   type="search"
                   name="q"
                   value="{{ q }}"
                   maxlength="100"
                   placeholder="Find a list…"
                   aria-label="Find a reading list">


            {% if current_user %}

                <select name="show"
                        aria-label="List visibility filter">

                    <option value="all"
                        {% if show == 'all' %}selected{% endif %}>

                        Public lists

                    </option>

                    <option value="mine"
                        {% if show == 'mine' %}selected{% endif %}>

                        My lists

                    </option>

                </select>

            {% endif %}


            <select name="sort"
                    aria-label="Sort lists">

                {% for value, label in [
                    ('newest', 'Newest'),
                    ('popular', 'Most liked'),
                    ('title', 'Title A–Z')
                ] %}

                    <option value="{{ value }}"
                        {% if sort == value %}selected{% endif %}>

                        {{ label }}

                    </option>

                {% endfor %}

            </select>

            <button class="secondary"
                    type="submit">

                Apply

            </button>

        </form>

    </div>


    <!-- Reading list cards -->

    <section class="list-grid">

        {% for item in lists %}

            <article class="list-card">

                <a class="preview"

                   href="{{ url_for(
                       'routes.list_detail',
                       list_id=item.id
                   ) }}"

                   aria-label="Open {{ item.title }}">

                    {% for book in previews[item.id] %}

                        {{ list_cover(book, 'mini-cover') }}

                    {% else %}

                        <span class="list-muted">
                            No books yet
                        </span>

                    {% endfor %}

                </a>


                <h3 class="list-title">

                    <a href="{{ url_for(
                        'routes.list_detail',
                        list_id=item.id
                    ) }}">

                        {{ item.title }}

                    </a>

                </h3>


                <div class="meta">

                    <a href="{{ url_for(
                        'routes.member_profile',
                        username=item.owner_username
                    ) }}">

                        @{{ item.owner_username }}

                    </a>

                    · {{ 'Public' if item.is_public
                         else 'Private' }}

                </div>


                <p class="description">
                    {{ item.description }}
                </p>


                <div class="card-footer">

                    <span>{{ item.book_count }} books</span>

                    <span>♥ {{ item.like_count }} likes</span>

                </div>

            </article>

        {% else %}

            <p class="empty">
                No reading lists found.
            </p>

        {% endfor %}

    </section>

</main>


<script>

const menu = document.getElementById("menu");
const nav = document.getElementById("nav");

if (menu && nav) {

    menu.addEventListener("click", () => {

        menu.setAttribute(
            "aria-expanded",
            String(nav.classList.toggle("open"))
        );

    });

}

</script>

</body>
</html>
"""



DETAIL = """
{% from "_list_cover.html" import list_cover %}

<main class="container">

    {% for message in get_flashed_messages() %}

        <p class="list-notice" role="status">
            {{ message }}
        </p>

    {% endfor %}


    <p class="breadcrumb">

        <a href="{{ url_for('routes.list') }}">
            Lists
        </a>

        / {{ item.title }}

    </p>


    <!-- Reading list introduction -->

    <section class="hero">

        <div>

            <span class="eyebrow">

                {{ 'Public' if item.is_public
                   else 'Private' }} reading list

            </span>

            <h1>{{ item.title }}</h1>


            <div class="curator">

                <span class="avatar">

                    {{ item.owner_name[0]|upper }}

                </span>

                <span>

                    Curated by

                    <a href="{{ url_for(
                        'routes.member_profile',
                        username=item.owner_username
                    ) }}">

                        {{ item.owner_name }}

                    </a>

                </span>

            </div>


            <p class="description">

                {{ item.description or 'No description yet.' }}

            </p>


            <div class="stats">

                <span>

                    <strong>{{ item.book_count }}</strong>
                    books

                </span>

                {% if item.is_public %}

                    <span>

                        <strong>{{ item.like_count }}</strong>
                        likes

                    </span>

                {% endif %}

            </div>


            <div class="stats">

                {% if current_user and item.is_public %}

                    <form method="post"
                          action="{{ url_for(
                              'routes.like_list',
                              list_id=item.id
                          ) }}">

                        <input type="hidden"
                               name="_csrf_token"
                               value="{{ csrf_token() }}">

                        <input type="hidden"
                               name="liked"
                               value="{{ 0 if liked else 1 }}">

                        <button class="list-button"
                                type="submit">

                            {{ 'Unlike' if liked
                               else '♥ Like list' }}

                        </button>

                    </form>

                {% elif not current_user %}

                    <a class="btn"
                       href="{{ url_for('routes.login') }}">

                        Sign in to like

                    </a>

                {% endif %}


                {% if own_list %}

                    <a class="back-link"
                       href="#manage-list">

                        Manage list

                    </a>

                {% endif %}

            </div>

        </div>


        <!-- List cover preview -->

        <div class="preview">

            {% for book in books[:3] %}

                {{ list_cover(book, 'cover') }}

            {% else %}

                <p class="muted">
                    No books yet.
                </p>

            {% endfor %}

        </div>

    </section>


    <div class="layout">


        <!-- Books in the list -->

        <section class="panel" id="list-books">

            <h2>

                Books in this list ({{ item.book_count }})

            </h2>


            <!-- Owner-only add book form -->

            {% if own_list %}

                {% if available %}

                    <form class="list-form"
                          method="post"
                          action="{{ url_for('routes.add_list_book') }}">

                        <input type="hidden"
                               name="_csrf_token"
                               value="{{ csrf_token() }}">

                        <input type="hidden"
                               name="list_id"
                               value="{{ item.id }}">

                        <label for="book_id">
                            Add a book
                        </label>

                        <select id="book_id"
                                name="book_id"
                                required>

                            <option value="">
                                Choose a book
                            </option>

                            {% for book in available %}

                                <option value="{{ book.id }}">

                                    {{ book.title }}

                                </option>

                            {% endfor %}

                        </select>

                        <button class="list-button"
                                type="submit">

                            Add book

                        </button>

                    </form>

                {% else %}

                    <p class="muted">
                        No more catalogue books to add.
                    </p>

                {% endif %}

            {% endif %}


            <!-- List entries -->

            <ol class="book-list">

                {% for book in books %}

                    <li class="book-row">

                        <span class="position">
                            {{ loop.index }}
                        </span>

                        <a href="{{ url_for(
                            'routes.book_detail',
                            slug=book.slug
                        ) }}">

                            {{ list_cover(book, 'cover') }}

                        </a>


                        <div>

                            <h3>

                                <a href="{{ url_for(
                                    'routes.book_detail',
                                    slug=book.slug
                                ) }}">

                                    {{ book.title }}

                                </a>

                            </h3>

                            <span class="author">

                                {{ book.author_names
                                   or 'Unknown author' }}

                                · {{ book.publication_year
                                     or 'Unknown year' }}

                            </span>

                            <p>{{ book.description or '' }}</p>


                            {% if own_list %}

                                <form method="post"

                                      action="{{ url_for(
                                          'routes.remove_list_book',
                                          list_id=item.id,
                                          book_id=book.id
                                      ) }}">

                                    <input type="hidden"
                                           name="_csrf_token"
                                           value="{{ csrf_token() }}">

                                    <button class="list-secondary"
                                            type="submit">

                                        Remove book

                                    </button>

                                </form>

                            {% endif %}

                        </div>

                    </li>

                {% else %}

                    <li class="empty">
                        This list is empty.
                    </li>

                {% endfor %}

            </ol>

        </section>


        <!-- List management sidebar -->

        <aside class="panel" id="manage-list">

            {% if own_list %}

                <h2>Edit list</h2>

                <form class="list-form"
                      method="post"
                      action="{{ url_for(
                          'routes.edit_list',
                          list_id=item.id
                      ) }}">

                    <input type="hidden"
                           name="_csrf_token"
                           value="{{ csrf_token() }}">

                    <label for="edit_title">
                        Title
                    </label>

                    <input id="edit_title"
                           name="title"
                           value="{{ item.title }}"
                           maxlength="80"
                           required>

                    <label for="edit_description">
                        Description
                    </label>

                    <textarea id="edit_description"
                              name="description"
                              maxlength="300"
                              rows="4">{{ item.description }}</textarea>


                    <label for="edit_visibility">
                        Visibility
                    </label>

                    <select id="edit_visibility"
                            name="is_public">

                        <option value="1"
                            {% if item.is_public %}selected{% endif %}>

                            Public

                        </option>

                        <option value="0"
                            {% if not item.is_public %}selected{% endif %}>

                            Private

                        </option>

                    </select>

                    <small class="muted">

                        Making a list private removes
                        its previous likes.

                    </small>

                    <button class="list-button"
                            type="submit">

                        Save changes

                    </button>

                </form>


                <!-- Delete list -->

                <form method="post"

                      action="{{ url_for(
                          'routes.delete_list',
                          list_id=item.id
                      ) }}"

                      onsubmit="return confirm('Delete this list and all its entries?');">

                    <input type="hidden"
                           name="_csrf_token"
                           value="{{ csrf_token() }}">

                    <button class="list-secondary list-danger"
                            type="submit">

                        Delete list

                    </button>

                </form>


            {% else %}


                <h2>About this list</h2>

                <dl class="facts">

                    <div>

                        <dt>Created</dt>

                        <dd>{{ item.created_at[:10] }}</dd>

                    </div>

                    <div>

                        <dt>Updated</dt>

                        <dd>{{ item.updated_at[:10] }}</dd>

                    </div>

                    <div>

                        <dt>Books</dt>

                        <dd>{{ item.book_count }}</dd>

                    </div>

                </dl>


            {% endif %}


            <p>

                <a class="back-link"
                   href="{{ url_for('routes.list') }}">

                    Browse all lists

                </a>

            </p>

        </aside>

    </div>

</main>

</body>
</html>
"""


PROFILE_LISTS = """
<section class="panel" id="reading-lists">

    <div class="section-head">

        <h2>

            {{ 'My reading lists' if own_profile
               else 'Public reading lists' }}

        </h2>

        <a class="small-link"
           href="{{ url_for(
               'routes.list',
               show='mine' if own_profile else 'all'
           ) }}">

            Browse lists

        </a>

    </div>


    {% for item in member_lists %}

        <div class="list-row">

            <h3>

                <a href="{{ url_for(
                    'routes.list_detail',
                    list_id=item.id
                ) }}">

                    {{ item.title }}

                </a>

            </h3>

            <p>

                {{ item.book_count }} books

                · {{ 'Public' if item.is_public else 'Private' }}

                · {{ item.like_count }} likes

            </p>

        </div>

    {% else %}

        <p class="muted">
            No reading lists yet.
        </p>

    {% endfor %}

</section>
"""


ADD_TO_LIST = """
<section class="panel">

    <h2>Add to a list</h2>

    {% if current_user %}

        {% if owned_lists %}

            <form class="list-form"
                  method="post"
                  action="{{ url_for('routes.add_list_book') }}">

                <input type="hidden"
                       name="_csrf_token"
                       value="{{ csrf_token() }}">

                <input type="hidden"
                       name="book_id"
                       value="{{ book.id }}">

                <label for="list_id">
                    My reading lists
                </label>

                <select id="list_id"
                        name="list_id"
                        required>

                    <option value="">
                        Choose a list
                    </option>

                    {% for item in owned_lists %}

                        <option value="{{ item.id }}">

                            {{ item.title }}

                        </option>

                    {% endfor %}

                </select>

                <button class="list-button"
                        type="submit">

                    Add book to list

                </button>

            </form>

        {% else %}

            <p class="muted">

                You have not created a reading list yet.

            </p>

            <a class="btn"
               href="{{ url_for(
                   'routes.list',
                   _anchor='create-list'
               ) }}">

                Create a list

            </a>

        {% endif %}

    {% else %}

        <p class="muted">

            <a href="{{ url_for('routes.login') }}">

                Sign in

            </a>

            to add books to a list.

        </p>

    {% endif %}

</section>
"""


CSS = """
.list-form-panel {
    margin-bottom: 26px;
    scroll-margin-top: 20px;
}

.list-form {
    display: grid;
    gap: 10px;
    margin: 15px 0 18px;
}

.list-form label {
    color: var(--muted);
    font-size: 13px;
    font-weight: 650;
}

.list-form input:not([type="hidden"]),
.list-form textarea,
.list-form select,
.tools select {
    width: 100%;
    min-width: 0;
    background: var(--bg);
    color: var(--ink);
    border: 1px solid var(--line);
    border-radius: 7px;
    padding: 10px;
    font: inherit;
}

.tools select {
    width: auto;
}

.list-form textarea {
    resize: vertical;
}

.list-button,
.list-secondary {
    border-radius: 7px;
    padding: 9px 13px;
    cursor: pointer;
    font: 650 13px system-ui;
}

.list-button {
    background: #e6b76e;
    color: #141e21;
    border: 1px solid #e6b76e;
}

.list-secondary {
    background: transparent;
    color: var(--muted);
    border: 1px solid var(--line);
    margin-top: 10px;
}

.list-danger {
    color: #f3a69a;
}

.list-muted {
    color: var(--muted);
    font-size: 13px;
}

.list-cover {
    position: relative;
    overflow: hidden;
    display: grid;
    place-items: center;
    background: linear-gradient(
        145deg, #71836b, #30423b
    );
    color: #fff1d6;
    text-align: center;
    overflow-wrap: anywhere;
}

.list-cover span {
    font: 500 clamp(11px, 1.4vw, 19px)/1.12 Georgia, serif;
}

.list-cover:nth-child(even) {
    background: linear-gradient(
        145deg, #9a7364, #54353c
    );
}

.list-cover img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.list-notice {
    border: 1px solid var(--line);
    background: #a5bca812;
    color: #a5bca8;
    padding: 12px;
    border-radius: 7px;
}

.description,
.book-row p {
    overflow-wrap: anywhere;
    white-space: pre-wrap;
}

h1 {
    overflow-wrap: anywhere;
}

[hidden] {
    display: none !important;
}
"""


def prepare():

    marker = "<!-- lists-phase7 -->"

    edits = {}

    for name, start, body in [

        ("lists.html",
         '<section class="hero">',
         DIRECTORY),

        ("list_detail.html",
         '<main class="container">',
         DETAIL),

        ("profile.html",
         None,
         PROFILE_LISTS),

        ("book_detail.html",
         None,
         ADD_TO_LIST)

    ]:

        path = TEMPLATES / name

        old = path.read_text(encoding="utf-8")

        if marker in old:
            continue


        if start:

            new = old[:old.index(start)] + body


        elif name == "profile.html":

            reviews_start = old.find('id="reviews"')

            if reviews_start == -1:

                reviews_start = old.find("id='reviews'")


            insert_at = -1


            if reviews_start != -1:

                section_end = old.find(
                    "</section>",
                    reviews_start
                )

                if section_end != -1:

                    insert_at = (
                        section_end + len("</section>")
                    )



            if insert_at == -1:

                insert_at = old.rfind("</main>")


            if insert_at == -1:

                raise ValueError(
                    "Could not locate the profile main content."
                )


            new = (

                old[:insert_at]

                + body

                + old[insert_at:]

            )


            # Add Lists to the profile navigation

            new = new.replace(

                '<a href="#reviews">Reviews</a>',

                '<a href="#reviews">Reviews</a> <a href="#reading-lists">Lists</a>',

                1

            )



        else:

            anchor = '{% include "_reading_activity.html" %}'



            if anchor not in old:

                anchor = "{% include '_reading_activity.html' %}"


            if anchor not in old:

                raise ValueError(
                    "Reading activity component not found."
                )


            new = old.replace(

                anchor,

                anchor + "\n" + body,

                1

            )


        if name == "list_detail.html":

            new = re.sub(

                r"<title>.*?</title>",

                "<title>{{ item.title }} | Booksd</title>",

                new,

                count=1

            )



        stylesheet = """
<link rel="stylesheet" href="{{ url_for('static', filename='css/reading_lists.css') }}">
</head>
"""

        new = new.replace(

            "</head>",

            marker + stylesheet,

            1

        )

        edits[path] = new



    BACKUP.mkdir(exist_ok=True)



    for path, result in edits.items():

        backup = BACKUP / path.name

        if not backup.exists():

            shutil.copy2(
                path,
                backup
            )

        path.write_text(
            result,
            encoding="utf-8"
        )



    (
        TEMPLATES / "_list_cover.html"
    ).write_text(
        COVER,
        encoding="utf-8"
    )



    (
        ROOT / "static" / "css" / "reading_lists.css"
    ).write_text(
        CSS,
        encoding="utf-8"
    )


    print("Phase 7 templates are ready.")


if __name__ == "__main__":

    prepare()