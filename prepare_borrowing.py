from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent

TEMPLATES = ROOT / "templates"

BACKUP = ROOT / "borrowing_template_backup"


BODY = """
<section class="hero">

    <div class="container hero-inner">

        <div>

            <h1>Borrow a book. Share a story.</h1>

            <p>
                Find physical books offered by Booksd members,
                request a loan, and manage your borrowed
                and lent copies.
            </p>

        </div>

    </div>

</section>


<main class="container">

    {% for message in get_flashed_messages() %}

        <p class="loan-notice" role="status">

            {{ message }}

        </p>

    {% endfor %}


    <!-- Borrowing navigation -->

    <div class="toolbar">

        <div class="tabs">

            {% for value, label in [

                ('browse', 'Browse books'),

                ('requests', 'Requests'),

                ('loans', 'My loans'),

                ('history', 'History'),

                ('copies', 'My copies')

            ] %}


                {% if current_user or value == 'browse' %}


                    <a class="tab"

                       href="{{ url_for(
                           'routes.borrowing',
                           tab=value
                       ) }}"

                       {% if tab == value %}

                           aria-current="page"

                       {% endif %}>

                        {{ label }}

                    </a>


                {% endif %}


            {% endfor %}

        </div>


        {% if not current_user %}

            <a class="secondary"
               href="{{ url_for('routes.login') }}">

                Sign in to borrow or lend

            </a>

        {% endif %}

    </div>


    <!-- Search and filters -->

    {% if tab == 'browse' %}

        <form class="filters loan-filters"

              method="get"

              action="{{ url_for('routes.borrowing') }}">


            {% if book_id is not none %}

                <input type="hidden"
                       name="book_id"
                       value="{{ book_id }}">

            {% endif %}


            <input type="search"
                   name="q"
                   value="{{ q }}"
                   maxlength="100"
                   placeholder="Title, author or owner"
                   aria-label="Search copies">


            <select name="genre"
                    aria-label="Genre">

                <option value="">

                    All genres

                </option>


                {% for genre in genres %}

                    <option value="{{ genre.id }}"

                        {% if genre.id == genre_id %}

                            selected

                        {% endif %}>

                        {{ genre.name }}

                    </option>

                {% endfor %}

            </select>


            <select name="availability"
                    aria-label="Availability">

                <option value="all"

                    {% if availability != 'available' %}

                        selected

                    {% endif %}>

                    All copies

                </option>

                <option value="available"

                    {% if availability == 'available' %}

                        selected

                    {% endif %}>

                    Available only

                </option>

            </select>


            <button class="secondary" type="submit">

                Find copies

            </button>


            <a class="secondary"
               href="{{ url_for('routes.borrowing') }}">

                Reset

            </a>

        </form>

    {% endif %}


    <!-- Offer a new physical copy -->

    {% if tab == 'copies' %}

        <section class="card loan-offer">

            <h2>Offer a copy for borrowing</h2>


            {% if editions %}

                <form class="loan-form"

                      method="post"

                      action="{{ url_for('routes.offer_copy') }}">


                    <input type="hidden"
                           name="_csrf_token"
                           value="{{ csrf_token() }}">


                    <label for="edition_id">

                        Book edition

                    </label>


                    <select id="edition_id"

                            name="edition_id"

                            required>

                        <option value="">

                            Choose a physical edition

                        </option>


                        {% for edition in editions %}

                            <option value="{{ edition.id }}">

                                {{ edition.title }}

                                — {{ edition.language }}

                                · {{ edition.format|capitalize }}

                                {% if edition.publication_year %}

                                    · {{ edition.publication_year }}

                                {% endif %}

                            </option>

                        {% endfor %}

                    </select>


                    <label for="condition">

                        Condition

                    </label>


                    <select id="condition"

                            name="condition"

                            required>


                        {% for value, label in conditions.items() %}

                            <option value="{{ value }}">

                                {{ label }}

                            </option>

                        {% endfor %}

                    </select>


                    <button class="primary"
                            type="submit">

                        List my copy

                    </button>


                </form>


                <p class="loan-note">

                    Only offer physical copies you own.
                    Each submission represents a separate copy.

                </p>


            {% else %}


                <p class="loan-note">

                    No physical editions have been recorded yet.

                </p>


            {% endif %}

        </section>

    {% endif %}


    <!-- Browse or manage copies -->

    {% if tab in ['browse', 'copies'] %}


        <div class="section-head">

            <h2>

                {{ 'My physical copies' if tab == 'copies'
                   else 'Books to borrow' }}

            </h2>

            <span id="count">

                {{ copies|length }} copies

            </span>

        </div>


        <section class="grid">


            {% for copy in copies %}


                <article class="card">


                    <!-- Book cover -->

                    <a class="cover loan-cover"

                       href="{{ url_for(
                           'routes.book_detail',
                           slug=copy.slug
                       ) }}">


                        <small>

                            {{ copy.author_names or 'Unknown author' }}

                        </small>

                        <span>{{ copy.title }}</span>

                        <small>

                            {{ copy.format|capitalize }}

                        </small>


                        {% if copy.cover_url %}

                            <img src="{{ copy.cover_url }}"

                                 alt="Cover of {{ copy.title }}"

                                 loading="lazy"

                                 onerror="this.hidden=true">

                        {% endif %}

                    </a>


                    <!-- Book information -->

                    <h3 class="book-title">

                        <a href="{{ url_for(
                            'routes.book_detail',
                            slug=copy.slug
                        ) }}">

                            {{ copy.title }}

                        </a>

                    </h3>


                    <p class="author">

                        {{ copy.author_names or 'Unknown author' }}

                    </p>


                    <div class="meta">

                        <span>

                            Owner:

                            <a href="{{ url_for(
                                'routes.member_profile',
                                username=copy.owner_username
                            ) }}">

                                @{{ copy.owner_username }}

                            </a>

                        </span>

                        <span>

                            {{ copy.language }}

                            · {{ copy.format|capitalize }}

                        </span>

                        <span>

                            Condition: {{ conditions[copy.condition] }}

                        </span>


                        <!-- Availability status -->

                        {% if not copy.is_active %}

                            <span class="tag unavailable">

                                Hidden

                            </span>


                        {% elif copy.loan_status == 'pending' %}

                            <span class="tag pending">

                                Reserved

                            </span>


                        {% elif copy.loan_status == 'borrowed' %}

                            <span class="tag borrowed">

                                On loan

                            </span>


                        {% else %}

                            <span class="tag available">

                                Available

                            </span>

                        {% endif %}

                    </div>


                    <!-- Manage personal copy -->

                    {% if tab == 'copies' %}


                        {% if copy.loan_status == 'available' %}


                            <form method="post"

                                  action="{{ url_for(
                                      'routes.change_copy',
                                      copy_id=copy.id
                                  ) }}">


                                <input type="hidden"
                                       name="_csrf_token"
                                       value="{{ csrf_token() }}">

                                <input type="hidden"
                                       name="is_active"
                                       value="{{ 0 if copy.is_active else 1 }}">


                                <button class="secondary"
                                        type="submit">

                                    {{ 'Hide copy' if copy.is_active
                                       else 'Make available' }}

                                </button>

                            </form>


                        {% else %}


                            <a class="secondary"

                               href="{{ url_for(
                                   'routes.borrowing',

                                   tab='requests'
                                   if copy.loan_status == 'pending'
                                   else 'loans'
                               ) }}">

                                Manage request or loan

                            </a>


                        {% endif %}


                    {% elif current_user
                           and copy.owner_id == current_user.id %}


                        <a class="secondary"

                           href="{{ url_for(
                               'routes.borrowing',
                               tab='copies'
                           ) }}">

                            Manage my copy

                        </a>


                    {% elif copy.loan_status != 'available' %}


                        <p class="loan-note">

                            This copy is not available right now.

                        </p>


                    <!-- Request a loan -->

                    {% elif current_user %}


                        <form class="loan-form"

                              method="post"

                              action="{{ url_for(
                                  'routes.request_loan',
                                  copy_id=copy.id
                              ) }}">


                            <input type="hidden"
                                   name="_csrf_token"
                                   value="{{ csrf_token() }}">


                            <label for="duration-{{ copy.id }}">

                                Loan period

                            </label>

                            <select id="duration-{{ copy.id }}"

                                    name="duration">

                                <option value="7">

                                    7 days

                                </option>

                                <option value="14" selected>

                                    14 days

                                </option>

                                <option value="21">

                                    21 days

                                </option>

                            </select>


                            <button class="primary"
                                    type="submit">

                                Request loan

                            </button>


                        </form>


                    {% else %}


                        <a class="primary"
                           href="{{ url_for('routes.login') }}">

                            Sign in to request

                        </a>


                    {% endif %}


                </article>


            {% else %}


                <p class="empty">

                    No copies found.

                    {% if tab == 'copies' %}

                        Offer your first copy above.

                    {% else %}

                        Members can offer copies from My copies
                        after signing in.

                    {% endif %}

                </p>


            {% endfor %}

        </section>


    {% else %}


        <!-- Loan requests and history -->

        <div class="section-head">

            <h2>

                {{ {

                    'requests': 'Loan requests',

                    'loans': 'Active loans',

                    'history': 'Borrowing history'

                }[tab] }}

            </h2>

            <span id="count">

                {{ records|length }} records

            </span>

        </div>


        <div class="loan-records">


            {% for loan in records %}


                {% set owner = current_user.id == loan.owner_id %}


                <article class="card loan-record">


                    <div>

                        <h3 class="book-title">

                            <a href="{{ url_for(
                                'routes.book_detail',
                                slug=loan.slug
                            ) }}">

                                {{ loan.title }}

                            </a>

                        </h3>


                        <p class="author">


                            {% if owner %}


                                Lender · Borrower:

                                <a href="{{ url_for(
                                    'routes.member_profile',
                                    username=loan.borrower_username
                                ) }}">

                                    @{{ loan.borrower_username }}

                                </a>


                            {% else %}


                                Borrower · Owner:

                                <a href="{{ url_for(
                                    'routes.member_profile',
                                    username=loan.owner_username
                                ) }}">

                                    @{{ loan.owner_username }}

                                </a>


                            {% endif %}


                        </p>


                        <p class="loan-note">

                            Requested {{ loan.requested_at[:10] }}

                            · {{ loan.duration_days }} days


                            {% if loan.due_date %}

                                · Due {{ loan.due_date }}

                            {% endif %}


                            {% if loan.returned_at %}

                                · Returned {{ loan.returned_at[:10] }}

                            {% endif %}

                        </p>


                        <span class="tag {{ loan.status }}">

                            {{ loan.status|capitalize }}

                        </span>


                        {% if loan.status == 'borrowed'
                              and loan.due_date < today %}

                            <span class="tag loan-overdue">

                                Overdue

                            </span>

                        {% endif %}

                    </div>


                    <!-- Request and loan actions -->

                    {% if loan.status == 'pending'

                          or (loan.status == 'borrowed' and owner) %}


                        <form class="loan-actions"

                              method="post"

                              action="{{ url_for(
                                  'routes.loan_action',
                                  loan_id=loan.id
                              ) }}">


                            <input type="hidden"
                                   name="_csrf_token"
                                   value="{{ csrf_token() }}">


                            {% if loan.status == 'pending'
                                  and owner %}


                                <button class="primary"

                                        name="action"

                                        value="approve"

                                        type="submit">

                                    Approve &amp; confirm handover

                                </button>


                                <button class="secondary"

                                        name="action"

                                        value="reject"

                                        type="submit">

                                    Reject request

                                </button>


                            {% elif loan.status == 'pending' %}


                                <button class="secondary"

                                        name="action"

                                        value="cancel"

                                        type="submit">

                                    Cancel request

                                </button>


                            {% else %}


                                <button class="primary"

                                        name="action"

                                        value="return"

                                        type="submit">

                                    Confirm return

                                </button>


                            {% endif %}


                        </form>


                    {% endif %}


                </article>


            {% else %}


                <p class="empty">

                    No records in this section.

                </p>


            {% endfor %}


        </div>


    {% endif %}


    <!-- Borrowing instructions -->

    <section class="how">

        <h2>How borrowing works</h2>

        <div class="steps">

            <div>

                <b>Find or offer a book</b>

                <p>

                    Members list copies they own.

                </p>

            </div>

            <div>

                <b>Request a loan</b>

                <p>

                    The request reserves the copy.
                    Owners approve when the book
                    is handed over.

                </p>

            </div>

            <div>

                <b>Return the book</b>

                <p>

                    The owner confirms the physical return.
                    The copy becomes available again.

                </p>

            </div>

        </div>

    </section>


</main>

</body>
</html>
"""


# Individual book page borrowing component

BOOK_PANEL = """
{{ available_copies }} available physical copies.

<a class="btn"
   href="{{ url_for(
       'routes.borrowing',
       book_id=book.id
   ) }}">

    View copies

</a>
"""


# Additional CSS

CSS = """
<style>

.tabs .tab[aria-current="page"] {
    color: var(--accent);
    background: #e6b76e20;
}

.loan-filters {
    margin-bottom: 24px;
}

.loan-form {
    display: grid;
    gap: 9px;
    margin-top: 12px;
}

.loan-form label {
    color: var(--muted);
    font-size: 13px;
}

.loan-form select {
    width: 100%;
}

.loan-offer {
    margin-bottom: 25px;
}

.loan-note {
    color: var(--muted);
    font-size: 13px;
    line-height: 1.6;
}

.loan-notice {
    color: #b5dfbc;
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 7px;
    padding: 12px;
}

.loan-cover {
    position: relative;
    overflow: hidden;
    --light: #71836b;
    --dark: #30423b;
    --cover-ink: #fff1d6;
}

.loan-cover img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.loan-cover img[hidden] {
    display: none;
}

.loan-records {
    display: grid;
    gap: 12px;
}

.loan-record {
    flex-direction: row;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
}

.loan-record h3 {
    margin-top: 0;
}

.loan-actions {
    display: grid;
    gap: 8px;
}

.loan-overdue {
    background: #a54b3822;
    color: #ffc4b7;
}

.card h3,
.loan-note {
    overflow-wrap: anywhere;
}

</style>
"""


# Prepare existing templates

def prepare():

    marker = "<!-- borrowing-phase8 -->"

    edits = {}


    # Update the borrowing page

    path = TEMPLATES / "borrowing.html"

    old = path.read_text(encoding="utf-8")


    if marker not in old:

        header_end = old.find("</header>")


        if header_end == -1:

            raise ValueError(
                "Borrowing page header not found."
            )


        new = (

            old[:header_end + len("</header>")]

            + BODY

        )


        new = new.replace(

            "</head>",

            marker + CSS + "</head>",

            1

        )


        edits[path] = new


    # Update individual book pages

    path = TEMPLATES / "book_detail.html"

    old = path.read_text(encoding="utf-8")


    placeholder = "Online borrowing is not available yet."


    if placeholder in old:

        edits[path] = old.replace(

            placeholder,

            BOOK_PANEL,

            1

        )


    elif "available_copies" not in old:

        print(
            "Book detail: replace the old Borrowing message manually with BOOK_PANEL."
        )


    # Back up the original HTML files

    BACKUP.mkdir(exist_ok=True)


    for path, result in edits.items():

        saved = BACKUP / path.name


        if not saved.exists():

            shutil.copy2(
                path,
                saved
            )


        path.write_text(

            result,

            encoding="utf-8"

        )


    print("Phase 8 templates are ready.")


if __name__ == "__main__":

    prepare()