from pathlib import Path

import re
import shutil


ROOT = Path(__file__).resolve().parent

TEMPLATES = ROOT / "templates"

BACKUP = ROOT / "auth_template_backup"

CSS = ROOT / "static" / "css"


PAGES = [

    "booksd.html",
    "books.html",
    "book_detail.html",
    "author.html",
    "lists.html",
    "list_detail.html",
    "members.html",
    "profile.html",
    "journal.html",
    "article_detail.html",
    "borrowing.html",
    "login.html",
    "register.html",
    "search.html",
    "settings.html"

]


for name in PAGES:

    if not (TEMPLATES / name).is_file():

        raise SystemExit(
            "Missing template: " + name
        )


BACKUP.mkdir(exist_ok=True)

CSS.mkdir(parents=True, exist_ok=True)



(TEMPLATES / "_account_nav.html").write_text("""

{% if current_user %}

    <span class="account-name">
        @{{ current_user.username }}
    </span>

    <a href="{{ url_for('routes.settings') }}">
        Settings
    </a>

    <form
        class="account-logout"
        action="{{ url_for('routes.logout') }}"
        method="post"
    >

        <input
            type="hidden"
            name="_csrf_token"
            value="{{ csrf_token() }}"
        >

        <button type="submit">
            Sign out
        </button>

    </form>

{% else %}

    <a href="{{ url_for('routes.login') }}">
        Sign in
    </a>

    <a
        class="account-signup"
        href="{{ url_for('routes.register') }}"
    >
        Create account
    </a>

{% endif %}

""", encoding="utf-8")



(CSS / "account.css").write_text("""

.account-name {
    color: #e6b76e;
    font-weight: 700;
}

.account-logout {
    display: inline-flex;
    align-items: center;
    margin: 0;
    padding: 0;
}

.account-logout button {
    color: #b9c6c1;
    border: 1px solid #ffffff30;
    background: transparent;
    border-radius: 6px;
    padding: 6px 10px;
    font: inherit;
    cursor: pointer;
    min-height: 0;
}

.account-logout button:hover {
    color: #e6b76e;
}

.account-signup {
    color: #e6b76e;
    font-weight: 700;
}

.account-error,
.account-message {
    font-size: 13px;
    border-radius: 6px;
    padding: 10px 12px;
    margin: 12px 0;
}

.account-error {
    color: #ffd1c6;
    background: #77372d50;
}

.account-message {
    color: #bfe2c2;
    background: #37594355;
}

""", encoding="utf-8")


TOKEN = (
    '<input type="hidden" name="_csrf_token" '
    'value="{{ csrf_token() }}">'
)

INCLUDE = '{% include "_account_nav.html" %}'



def change_nav(match):

    nav = match.group(0)

    if INCLUDE in nav:

        return nav

    nav = re.sub(

        r"{% if not current_user %}.*?{% endif %}",

        "",

        nav,

        flags=re.S

    )

    nav = re.sub(

        r'<a\b[^>]*href="/(?:login|register|settings)"[^>]*>.*?</a>',

        "",

        nav,

        flags=re.S

    )

    return nav.replace(

        "</nav>",

        "    " + INCLUDE + "\n</nav>"

    )



def remove_listener(text, element):

    pattern = (

        r'(?m)^\$\("' + re.escape(element) +

        r'"\)\.addEventListener\("submit", event => \{\n.*?^\}\);\n'

    )

    return re.sub(pattern, "", text, flags=re.S)



for name in PAGES:

    path = TEMPLATES / name

    text = path.read_text(encoding="utf-8")

    original = text

    if INCLUDE not in text:

        text = re.sub(

            r"<nav\b[^>]*>.*?</nav>",

            change_nav,

            text,

            count=1,

            flags=re.S

        )

    if 'href="/static/css/account.css"' not in text:

        text = text.replace(

            "</head>",

            '<link rel="stylesheet" href="/static/css/account.css">\n</head>'

        )


    if name == "register.html" and 'name="_csrf_token"' not in text.split('<form id="register-form"')[1].split("</form>")[0]:

        text = text.replace(

            '<form id="register-form" method="post">',

            '<form id="register-form" action="{{ url_for(\'routes.register\') }}" method="post">\n' + TOKEN

        )

        text = text.replace(

            'id="name" name="name"',

            'id="name" name="name" value="{{ values.name }}"'

        )

        text = text.replace(

            'id="username" name="username"',

            'id="username" name="username" value="{{ values.username }}"'

        )

        text = text.replace(

            'id="email" name="email"',

            'id="email" name="email" value="{{ values.email }}" maxlength="254"'

        )

        text = text.replace(

            'minlength="12" aria-describedby',

            'minlength="12" maxlength="128" aria-describedby'

        )

        text = text.replace(

            '<p id="register-status" class="status" role="status"></p>',

            '{% if error %}<p class="account-error" role="alert">{{ error }}</p>{% endif %}'

        )

        text = remove_listener(
            text,
            "register-form"
        )


    if name == "login.html" and 'name="_csrf_token"' not in text.split('<form id="login-form"')[1].split("</form>")[0]:

        text = text.replace(

            '<form id="login-form" method="post">',

            '{% for message in get_flashed_messages() %}<p class="account-message" role="status">{{ message }}</p>{% endfor %}\n'

            '<form id="login-form" action="{{ url_for(\'routes.login\') }}" method="post">\n' + TOKEN

        )

        text = text.replace(

            'id="email" name="email"',

            'id="email" name="email" value="{{ email }}" maxlength="254"'

        )

        text = text.replace(

            'id="password" name="password"',

            'id="password" name="password" maxlength="128"'

        )

        text = text.replace(

            '<p class="status" id="login-status" role="status"></p>',

            '{% if error %}<p class="account-error" role="alert">{{ error }}</p>{% endif %}'

        )

        text = remove_listener(text, "login-form")


        text = re.sub(

            r'<button[^>]*id="forgot"[^>]*>.*?</button>',

            "",

            text

        )

        text = re.sub(

            r'<dialog id="reset-dialog".*?</dialog>',

            "",

            text,

            flags=re.S

        )

        text = re.sub(

            r'(?m)^\$\("forgot"\)\.addEventListener.*?(?=^</script>)',

            "",

            text,

            flags=re.S

        )


    if name == "settings.html" and 'value="{{ current_user.name }}"' not in text:

        text = text.replace(

            'aria-hidden="true">AM</div>',

            'aria-hidden="true">{{ current_user.name[:1]|upper }}</div>'

        )

        text = text.replace(

            "<h2>Alex Morgan</h2>",

            "<h2>{{ current_user.name }}</h2>"

        )

        text = text.replace(

            "<p>@bookshogun</p>",

            "<p>@{{ current_user.username }}</p>"

        )

        text = text.replace(

            'value="Alex Morgan"',

            'value="{{ current_user.name }}"'

        )

        text = text.replace(

            'value="bookshogun"',

            'value="{{ current_user.username }}"'

        )

        text = text.replace(

            'value="alex@example.com"',

            'value="{{ current_user.email }}"'

        )

        text = re.sub(

            r'(<textarea id="bio"[^>]*>).*?(</textarea>)',

            r'\1{{ current_user.bio }}\2',

            text,

            flags=re.S
        )
        text = text.replace(
            '<option selected>Science fiction</option>',
            '<option>Science fiction</option>'
        )
        text = text.replace(
            '<a class="text-link" href="/profile">View profile →</a>',
            ""
        )
        text = text.replace(
            '<form class="panel" id="settings-form" method="post">',
            '<form class="panel" id="settings-form" method="post">\n' + TOKEN
        )
        text = text.replace(
            'Saving will be enabled when the database is connected.',
            'Saving profile changes will be enabled in Phase 5.'
        )
    if name == "booksd.html":
        old = (
            '<a class="cta" href="/register">Get started — it\'s free '
            '<span aria-hidden="true">→</span></a>'
        )
        if '{% if current_user %}<a class="cta"' not in text:
            text = text.replace(
                old,
                '{% if current_user %}<a class="cta" href="/books">Explore books →</a>{% else %}'
                + old +
                '{% endif %}'
            )
    if text != original:
        backup_file = BACKUP / name
        if not backup_file.exists():
            shutil.copy2(path, backup_file)
        path.write_text(
            text,
            encoding="utf-8"
        )
print("Authentication templates are ready. Run python app.py.")