from flask import Blueprint

from auth import init_auth
from catalogue import init_catalogue
from activity import init_activity
from community import init_community
from reading_lists import init_lists
from borrowing import init_borrowing
from search import search_results
from journal import journal_index, article_page
from admin import init_admin


routes = Blueprint("routes", __name__)




init_auth(routes)
init_catalogue(routes)
init_activity(routes)
init_community(routes)
init_lists(routes)
init_borrowing(routes)
init_admin(routes)




@routes.get("/journal.html")
@routes.get("/journal")
def journal():

    return journal_index()




@routes.get("/article_detail.html")
@routes.get("/article-detail")
@routes.get("/journal/<slug>")
def article_detail(slug=None):

    return article_page(slug)




@routes.get("/search.html")
@routes.get("/search")
def search():

    return search_results()