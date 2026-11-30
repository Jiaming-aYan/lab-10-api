import html
import logging

from chalice import Chalice, NotFoundError, Response
from chalicelib.analyze import COLLECTION, DATABASE, analyze_book, connect

BUCKET = 'public-yff8km'
app = Chalice(app_name='book-analyzer')
logging.getLogger().setLevel(logging.INFO)

@app.on_s3_event(bucket=BUCKET, events=['s3:ObjectCreated:*'], suffix='.txt')
def analyze_new_book(event):
    """Analyze each newly uploaded text book."""
    analyze_book(event.bucket, event.key)


BOOK_FIELDS = {"runs": 0, "llm_analysis.at": 0}


@app.route("/")
def index():
    client = connect()
    try:
        count = client[DATABASE][COLLECTION].count_documents({})
    finally:
        client.close()
    return {"books": count}


@app.route("/books")
def list_books():
    query_params = app.current_request.query_params or {}
    book_filter = {}
    if "author" in query_params:
        book_filter["author"] = query_params["author"]

    client = connect()
    try:
        return list(client[DATABASE][COLLECTION].find(
            book_filter, {"title": 1, "author": 1}
        ).sort("title", 1))
    finally:
        client.close()


@app.route("/books/{key}")
def get_book(key):
    client = connect()
    try:
        book = client[DATABASE][COLLECTION].find_one({"_id": key}, BOOK_FIELDS)
    finally:
        client.close()
    if book is None:
        raise NotFoundError(f"No book with key {key}")
    return book


@app.route("/page")
def page():
    rows = []
    for book in list_books():
        key = html.escape(book["_id"])
        title = html.escape(book.get("title", "(no title)"))
        author = html.escape(book.get("author", "(unknown author)"))
        rows.append(f'<li><a href="books/{key}">{title}</a> by {author}</li>')
    body = "<!doctype html><title>My books</title><h1>My books</h1><ul>" + "".join(rows) + "</ul>"
    return Response(body=body, status_code=200, headers={"Content-Type": "text/html"})
