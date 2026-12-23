import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent

TEMPLATES = ROOT / "templates"

CSS = ROOT / "static" / "css"

BACKUP = ROOT / "template_backup"


PAGES = {

    "booksd.html": "/",

    "books.html": "/books",

    "book_detail.html": "/book-detail",

    "author.html": "/author",

    "lists.html": "/lists",

    "list_detail.html": "/list-detail",

    "members.html": "/members",

    "profile.html": "/profile",

    "journal.html": "/journal",

    "article_detail.html": "/article-detail",

    "borrowing.html": "/borrowing",

    "login.html": "/login",

    "register.html": "/register",

    "search.html": "/search",

    "settings.html": "/settings"

}


SECTIONS = {

    "books": "/books",

    "lists": "/lists",

    "members": "/members",

    "journal": "/journal",

    "signin": "/login",

    "signup": "/register"

}



missing = [

    name for name in PAGES

    if not (ROOT / name).is_file()

    and not (TEMPLATES / name).is_file()

]


if missing:

    raise SystemExit(
        "Missing HTML files: " + ", ".join(missing)
    )



TEMPLATES.mkdir(exist_ok=True)

CSS.mkdir(parents=True, exist_ok=True)

BACKUP.mkdir(exist_ok=True)



if not (CSS / "auth.css").exists():

    source = ROOT / "auth.css"

    if not source.exists():

        source = ROOT / "static" / "auth.css"

    if not source.is_file():

        raise SystemExit(
            "Place auth.css in the project root or static/css."
        )

    shutil.copy2(source, CSS / "auth.css")



for name in PAGES:

    target = TEMPLATES / name

    if not target.exists():

        shutil.copy2(ROOT / name, target)

    text = target.read_text(encoding="utf-8")

    original = text


    for old, new in {**PAGES, "index.html": "/"}.items():

        text = text.replace(
            f'href="{old}"',
            f'href="{new}"'
        )

    text = text.replace(
        'href="auth.css"',
        'href="/static/css/auth.css"'
    )


    text = re.sub(

        r'href="#(books|lists|members|journal|signin|signup)" data-(?:page|section)="[^"]+"',

        lambda match:
            'href="' + SECTIONS[match.group(1)] + '"',

        text

    )


    if name == "booksd.html":

        text = text.replace(

            'href="#" aria-label="Booksd home"',

            'href="/" aria-label="Booksd home"'

        )

        text = re.sub(

            r'<button class="([^"]+)" type="button" data-auth="(signin|signup)">(.*?)</button>',

            lambda m:

                '<a class="' + m.group(1) +

                '" href="' + SECTIONS[m.group(2)] +

                '">' + m.group(3) + '</a>',

            text

        )

        if 'id="search" role="search" action=' not in text:

            text = text.replace(

                'id="search" role="search"',

                'id="search" role="search" action="/search" method="get"'

            )

        text = text.replace(

            'id="search-input" type="search"',

            'id="search-input" name="q" type="search"'

        )

        text = re.sub(

            r"(?m)^\s*if \(query\) showInfo\('Book search'.*$",

            '  if (query) window.location.href = "/search?q=" + encodeURIComponent(query);',

            text

        )


    if name in {
        "booksd.html",
        "books.html",
        "lists.html",
        "members.html",
        "journal.html"
    }:

        if 'href="/borrowing"' not in text:

            text = re.sub(

                r'(<a[^>]*href="/login"[^>]*>)',

                r'<a href="/borrowing">Borrowing</a>\n      \1',

                text,

                count=1

            )


    if name == "books.html":

        text = text.replace(

            'if (button.dataset.action === "details") return showBook(book);',

            'if (button.dataset.action === "details") {\n'

            '    if (book.id === 1) return window.location.assign("/book-detail");\n'

            '    return showBook(book);\n  }'

        )

        if 'const phaseOneQuery' not in text:

            text = text.replace(

                '\nrender();\n</script>',

                '\nconst phaseOneQuery = new URLSearchParams(location.search).get("q");\n'

                'if (phaseOneQuery) $("search").value = phaseOneQuery;\n'

                'render();\n</script>'

            )

    if name == "lists.html" and 'window.location.assign("/list-detail")' not in text:

        text = text.replace(

            'if (list) openList(list);',

            'if (list && list.id === "f1") window.location.assign("/list-detail");\n'

            '    else if (list) openList(list);'

        )

    if name == "members.html":

        text = text.replace(

            'if(member) showProfile(member);',

            'if (member && member.id === 1) window.location.assign("/profile");\n'

            '    else if (member) showProfile(member);'

        )

    if name == "journal.html":

        text = text.replace(

            'if(story)openStory(story);',

            'if (story && story.id === 1) window.location.assign("/article-detail");\n'

            '  else if (story) openStory(story);'

        )

    if name == "profile.html" and 'href="/settings"' not in text:

        text = text.replace(

            '<a href="#borrowing">Borrowing</a>',

            '<a href="#borrowing">Borrowing</a>\n'

            '        <a href="/settings">Account settings</a>'

        )

    if name == "login.html":

        text = text.replace(

            "Connect this form to your Laravel login route.",

            "Login will be connected in Phase 2."

        )


    if text != original:

        backup_file = BACKUP / name

        if not backup_file.exists():

            shutil.copy2(target, backup_file)

        target.write_text(text, encoding="utf-8")


print("Templates and auth.css are ready. Run python app.py.")