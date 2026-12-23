from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent

TEMPLATES = ROOT / "templates"

BACKUP = ROOT / "community_template_backup"



MEMBERS = """
<main class="container">

    <div class="toolbar">

        <h2>{{ people|length }} members found</h2>

        <form class="controls"
              method="get"
              action="{{ url_for('routes.members') }}">

            <input type="search"
                   id="search"
                   name="q"
                   value="{{ q }}"
                   maxlength="100"
                   placeholder="Find a reader…"
                   aria-label="Search members">

            <select name="sort" aria-label="Sort members">

                {% for value, label in [
                    ('popular', 'Most followed'),
                    ('books', 'Most books read'),
                    ('reviews', 'Most reviews'),
                    ('name', 'Name A–Z'),
                    ('newest', 'Newest members')
                ] %}

                    <option value="{{ value }}"
                        {% if sort == value %}selected{% endif %}>

                        {{ label }}

                    </option>

                {% endfor %}

            </select>

            {% if current_user %}

                <select name="show" aria-label="Member filter">

                    <option value="all"
                        {% if show == 'all' %}selected{% endif %}>
                        All members
                    </option>

                    <option value="following"
                        {% if show == 'following' %}selected{% endif %}>
                        Following
                    </option>

                </select>

            {% endif %}

            <button type="submit" class="secondary">
                Apply
            </button>

            <a href="{{ url_for('routes.members') }}"
               class="secondary">
                Reset
            </a>

        </form>

    </div>


    <section class="member-grid">

        {% for person in people %}

            <article class="member-card">

                <a class="avatar"
                   href="{{ url_for(
                       'routes.member_profile',
                       username=person.username
                   ) }}"
                   aria-label="View {{ person.name }}'s profile">

                    {{ person.name[0]|upper }}

                </a>

                <h3 class="member-name">

                    <a href="{{ url_for(
                        'routes.member_profile',
                        username=person.username
                    ) }}">

                        {{ person.name }}

                    </a>

                </h3>

                <p class="handle">
                    @{{ person.username }}
                </p>

                <p class="genre">
                    {{ person.favourite_genre
                       or 'No favourite genre yet' }}
                </p>

                <div class="stats">

                    <div>
                        <strong>{{ person.read_count }}</strong>
                        Read
                    </div>

                    <div>
                        <strong>{{ person.review_count }}</strong>
                        Reviews
                    </div>

                    <div>
                        <strong>{{ person.follower_count }}</strong>
                        Followers
                    </div>

                </div>

                <a class="follow"
                   href="{{ url_for(
                       'routes.member_profile',
                       username=person.username
                   ) }}">

                    View profile

                </a>

            </article>

        {% else %}

            <p class="empty">
                No members match your search.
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



PROFILE = """
{% from "_book_card.html" import book_card %}

<main class="container">

    <p class="breadcrumb">

        <a href="{{ url_for('routes.members') }}">
            Members
        </a>

        / {{ member.name }}

    </p>


    <section class="profile">

        <div class="banner" aria-hidden="true"></div>

        <div class="profile-body">

            <div class="profile-top">

                <div class="avatar">
                    {{ member.name[0]|upper }}
                </div>

                <div class="identity">

                    <h1>{{ member.name }}</h1>

                    <p class="handle">
                        @{{ member.username }}
                    </p>

                </div>


                {% if own_profile %}

                    <a class="btn"
                       href="{{ url_for('routes.settings') }}">

                        Edit profile

                    </a>

                {% elif current_user %}

                    <form method="post"
                          action="{{ url_for(
                              'routes.follow_member',
                              username=member.username
                          ) }}">

                        <input type="hidden"
                               name="_csrf_token"
                               value="{{ csrf_token() }}">

                        <input type="hidden"
                               name="following"
                               value="{{ 0 if is_following else 1 }}">

                        <button class="btn profile-follow"
                                type="submit">

                            {{ 'Unfollow' if is_following else 'Follow' }}

                        </button>

                    </form>

                {% else %}

                    <a class="btn"
                       href="{{ url_for('routes.login') }}">

                        Sign in to follow

                    </a>

                {% endif %}

            </div>


            <p class="bio">
                {{ member.bio or 'No biography yet.' }}
            </p>


            <div class="profile-meta">

                <span>

                    Favourite genre:

                    <strong>
                        {{ member.favourite_genre or 'Not set' }}
                    </strong>

                </span>

                <span>
                    Member since {{ member.created_at[:10] }}
                </span>

            </div>


            <div class="stats">

                {% for label, count in [
                    ('Books read', member.read_count),
                    ('Reviews', member.review_count),
                    ('Followers', member.follower_count),
                    ('Following', member.following_count),
                    ('Favourites', stats.favourite_count)
                ] %}

                    <div class="stat">

                        <strong>{{ count }}</strong>

                        <span>{{ label }}</span>

                    </div>

                {% endfor %}

            </div>

        </div>

    </section>


    <nav class="profile-nav"
         aria-label="Profile sections">

        <a href="#favourites">Favourites</a>

        <a href="#activity">Reading activity</a>

        <a href="#reviews">Reviews</a>

        {% if own_profile %}

            <a href="{{ url_for('routes.settings') }}">
                Account settings
            </a>

        {% endif %}

    </nav>


    <div class="layout">

        <div>


            <!-- Favourite books -->

            <section class="panel" id="favourites">

                <div class="section-head">

                    <h2>Favourite books</h2>

                    <a class="small-link"
                       href="{{ url_for('routes.book') }}">

                        Browse books

                    </a>

                </div>

                <div class="catalogue-grid">

                    {% for book in favourites %}

                        {{ book_card(book) }}

                    {% else %}

                        <p class="catalogue-empty">

                            No favourite books yet.

                        </p>

                    {% endfor %}

                </div>

                {% if stats.favourite_count > 8 %}

                    <p class="muted">

                        Showing the 8 most recent favourites.

                    </p>

                {% endif %}

            </section>


            <!-- Reading activity -->

            <section class="panel" id="activity">

                <div class="section-head">

                    <h2>Recent reading activity</h2>

                </div>

                {% for item in recent %}

                    <div class="activity-row">

                        <div class="cover mini-cover"
                             aria-hidden="true">

                            {{ item.title }}

                        </div>

                        <div>

                            <h3>

                                <a href="{{ url_for(
                                    'routes.book_detail',
                                    slug=item.slug
                                ) }}">

                                    {{ item.title }}

                                </a>

                            </h3>

                            <small>

                                {{ statuses.get(
                                    item.status,
                                    'Status not set'
                                ) }}

                                · Updated {{ item.updated_at[:10] }}

                            </small>

                            {% if item.is_favourite %}

                                <small> · Favourite</small>

                            {% endif %}

                        </div>

                        {% if item.rating %}

                            <span class="stars">

                                {{ item.rating }}/5 ★

                            </span>

                        {% endif %}

                    </div>

                {% else %}

                    <p class="muted">

                        No reading activity yet.

                    </p>

                {% endfor %}

            </section>


            <!-- Member reviews -->

            <section class="panel" id="reviews">

                <div class="section-head">

                    <h2>Recent reviews</h2>

                </div>

                {% for review in reviews %}

                    <article class="review">

                        <h3>

                            <a href="{{ url_for(
                                'routes.book_detail',
                                slug=review.slug,
                                _anchor='reviews'
                            ) }}">

                                {{ review.title }}

                            </a>

                        </h3>

                        <div class="review-meta">

                            {% if review.rating %}

                                <span class="stars">

                                    {{ review.rating }}/5 ★

                                </span>

                            {% endif %}

                            <span>

                                Updated {{ review.updated_at[:10] }}

                            </span>

                        </div>

                        <p>{{ review.body }}</p>

                    </article>

                {% else %}

                    <p class="muted">No reviews yet.</p>

                {% endfor %}

            </section>

        </div>


        <!-- Reading statistics sidebar -->

        <aside class="side">

            <section class="panel">

                <div class="section-head">

                    <h2>Reading summary</h2>

                </div>

                <div class="side-stat">

                    <span>Want to read</span>

                    <b>{{ stats.want_count }}</b>

                </div>

                <div class="side-stat">

                    <span>Currently reading</span>

                    <b>{{ stats.reading_count }}</b>

                </div>

                <div class="side-stat">

                    <span>Books read</span>

                    <b>{{ member.read_count }}</b>

                </div>

                <div class="side-stat">

                    <span>Books rated</span>

                    <b>{{ stats.rating_count }}</b>

                </div>

                <div class="side-stat">

                    <span>Average rating given</span>

                    <b>

                        {{ '%.1f'|format(stats.average_rating)
                           if stats.rating_count else '—' }}

                    </b>

                </div>

            </section>

        </aside>

    </div>

</main>

</body>
</html>
"""


SETTINGS = """
<main class="container">

    <p class="breadcrumb">

        <a href="{{ url_for('routes.profile') }}">
            Profile
        </a>

        / Account settings

    </p>

    <h1>Account settings</h1>

    <p class="subtitle">

        Manage your personal information and reading preferences.

    </p>

    {% for message in get_flashed_messages() %}

        <p class="community-message" role="status">

            {{ message }}

        </p>

    {% endfor %}


    <div class="layout">

        <aside class="panel profile-card">

            <div class="avatar">

                {{ current_user.name[0]|upper }}

            </div>

            <h2>{{ current_user.name }}</h2>

            <p>@{{ current_user.username }}</p>

            <a class="text-link"
               href="{{ url_for('routes.profile') }}">

                View my profile

            </a>

        </aside>


        <form class="panel"
              method="post"
              action="{{ url_for('routes.settings') }}">

            <input type="hidden"
                   name="_csrf_token"
                   value="{{ csrf_token() }}">

            <h2>Edit profile</h2>

            {% if error %}

                <p class="community-error" role="alert">

                    {{ error }}

                </p>

            {% endif %}


            <div class="fields">

                <div class="field">

                    <label for="name">Full name</label>

                    <input id="name"
                           name="name"
                           value="{{ values.name }}"
                           maxlength="80"
                           required
                           autocomplete="name">

                </div>


                <div class="field">

                    <label for="username">Username</label>

                    <input id="username"
                           name="username"
                           value="{{ values.username }}"
                           minlength="3"
                           maxlength="24"
                           pattern="[A-Za-z0-9_]{3,24}"
                           required
                           autocomplete="username">

                </div>


                <div class="field full">

                    <label for="email">
                        Email address (private)
                    </label>

                    <input id="email"
                           name="email"
                           type="email"
                           value="{{ values.email }}"
                           maxlength="254"
                           required
                           autocomplete="email">

                </div>


                <div class="field full">

                    <label for="current_password">

                        Current password
                        (only required to change email)

                    </label>

                    <input id="current_password"
                           name="current_password"
                           type="password"
                           maxlength="128"
                           autocomplete="current-password">

                </div>


                <div class="field full">

                    <label for="bio">Biography (public)</label>

                    <textarea id="bio"
                              name="bio"
                              maxlength="1000">{{ values.bio }}</textarea>

                </div>


                <div class="field full">

                    <label for="genre">
                        Favourite genre
                    </label>

                    <select id="genre" name="favourite_genre">

                        <option value="">Not set</option>

                        {% for genre in genres %}

                            <option value="{{ genre.id }}"

                                {% if values.favourite_genre_id == genre.id %}
                                    selected
                                {% endif %}>

                                {{ genre.name }}

                            </option>

                        {% endfor %}

                    </select>

                </div>

            </div>


            <div class="actions">

                <button class="btn" type="submit">

                    Save changes

                </button>

                <a class="text-link"
                   href="{{ url_for('routes.settings') }}">

                    Cancel changes

                </a>

            </div>

        </form>

    </div>

</main>

<footer>
    <div class="container">Booksd</div>
</footer>

</body>
</html>
"""



ACCOUNT_NAV = """
{% if current_user %}

    <a class="account-name"
       href="{{ url_for('routes.profile') }}">

        @{{ current_user.username }}

    </a>

    <a href="{{ url_for('routes.settings') }}">
        Settings
    </a>

    <form class="account-logout"
          action="{{ url_for('routes.logout') }}"
          method="post">

        <input type="hidden"
               name="_csrf_token"
               value="{{ csrf_token() }}">

        <button type="submit">Sign out</button>

    </form>

{% else %}

    <a href="{{ url_for('routes.login') }}">
        Sign in
    </a>

    <a class="account-signup"
       href="{{ url_for('routes.register') }}">

        Create account

    </a>

{% endif %}
"""


# Additional stylesheet

CSS = """
.member-card .avatar {
    --avatar-light: #839886;
    --avatar-dark: #344b40;
    --avatar-ink: #fff3cc;
}

.member-name,
.handle,
.identity,
.bio {
    overflow-wrap: anywhere;
}

.bio,
.review p {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.profile-follow {
    font: inherit;
    cursor: pointer;
}

.community-error,
.community-message {
    border: 1px solid var(--line);
    border-radius: 7px;
    padding: 10px 12px;
}

.community-error {
    color: #ffc4b7;
    background: #a54b3822;
}

.community-message {
    color: var(--green);
    background: #a5bca812;
}

@media (max-width: 600px) {

    .profile-top form {
        grid-column: 1 / -1;
    }

    .profile-top form .btn {
        width: 100%;
    }

}
"""


def prepare():

    marker = "<!-- community-phase6 -->"

    edits = {}


    for name, content in [

        ("members.html", MEMBERS),

        ("profile.html", PROFILE),

        ("settings.html", SETTINGS)

    ]:

        path = TEMPLATES / name

        old = path.read_text(encoding="utf-8")

        if marker in old:
            continue

        new = old[
            :old.index('<main class="container">')
        ] + content


        if name == "profile.html":

            new = new.replace(
                "<title>Alex Morgan | Booksd</title>",
                "<title>{{ member.name }} | Booksd</title>"
            )

            new = new.replace(
                "</head>",
                '<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'css/catalogue.css\') }}">\n</head>',
                1
            )


        new = new.replace(
            "</head>",
            marker
            + '\n<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'css/community.css\') }}">\n</head>',
            1
        )

        edits[path] = new



    edits[
        TEMPLATES / "_account_nav.html"
    ] = ACCOUNT_NAV



    path = TEMPLATES / "_book_reviews.html"

    old = path.read_text(encoding="utf-8")

    if "routes.member_profile" not in old:

        edits[path] = old.replace(

            "@{{ review.username }}",

            '<a href="{{ url_for(\'routes.member_profile\', username=review.username) }}">@{{ review.username }}</a>'

        )



    BACKUP.mkdir(exist_ok=True)

    for path, content in edits.items():

        saved = BACKUP / path.name

        if not saved.exists():

            shutil.copy2(path, saved)

        path.write_text(
            content,
            encoding="utf-8"
        )



    (
        ROOT / "static" / "css" / "community.css"
    ).write_text(
        CSS,
        encoding="utf-8"
    )


    print("Phase 6 templates are ready.")


if __name__ == "__main__":

    prepare()