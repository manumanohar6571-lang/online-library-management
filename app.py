"""Flask application for the Online Library Management System."""

import os
import sqlite3
from flask import Flask, g, jsonify, render_template, request

import database

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "library.db"))


def _get_payload() -> dict:
    """Read JSON payload if provided, otherwise fall back to form data."""
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form.to_dict()


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=DEFAULT_DB_PATH,
        SEED_DATA=True,
        TESTING=False,
    )

    if test_config is not None:
        app.config.update(test_config)

    database.init_db(
        app.config["DATABASE"],
        seed=bool(app.config.get("SEED_DATA")) and not bool(app.config.get("TESTING")),
    )

    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = database.get_connection(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(_exception=None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.get("/")
    def index():
        """Render the library management dashboard."""
        return render_template("index.html")

    @app.get("/health")
    def health():
        """Application and database health check endpoint for monitoring."""
        try:
            conn = get_db()
            conn.execute("SELECT 1").fetchone()
            stats = database.get_stats(conn)
            return (
                jsonify(
                    {
                        "status": "healthy",
                        "service": "online-library-management",
                        "database": "connected",
                        "stats": stats,
                    }
                ),
                200,
            )
        except sqlite3.Error as exc:
            return (
                jsonify(
                    {
                        "status": "unhealthy",
                        "service": "online-library-management",
                        "database": "error",
                        "error": str(exc),
                    }
                ),
                503,
            )

    @app.get("/api/books")
    def get_books():
        """List books with optional search query, status, and category filters."""
        query = request.args.get("q", "")
        status = request.args.get("status", "all")
        category = request.args.get("category", "all")

        conn = get_db()
        books = database.list_books(conn, query=query, status=status, category=category)
        stats = database.get_stats(conn)
        categories = database.list_categories(conn)
        return jsonify({"books": books, "stats": stats, "categories": categories}), 200

    @app.post("/api/books")
    def add_book():
        """Add a new book with title, author, and category."""
        data = _get_payload()
        title = str(data.get("title", "")).strip()
        author = str(data.get("author", "")).strip()
        category = str(data.get("category", "")).strip()

        if not title or not author or not category:
            return (
                jsonify(
                    {
                        "error": "Title, author, and category are all required."
                    }
                ),
                400,
            )

        conn = get_db()
        book = database.create_book(conn, title=title, author=author, category=category)
        stats = database.get_stats(conn)
        return (
            jsonify(
                {
                    "message": "Book added successfully.",
                    "book": book,
                    "stats": stats,
                }
            ),
            201,
        )

    @app.post("/api/books/<int:book_id>/issue")
    def issue_book(book_id: int):
        """Issue an available book to a student."""
        data = _get_payload()
        student_name = str(
            data.get("student_name") or data.get("student") or ""
        ).strip()

        if not student_name:
            return jsonify({"error": "Student name is required to issue a book."}), 400

        conn = get_db()
        book, error, status_code = database.issue_book(conn, book_id, student_name)
        if error:
            return jsonify({"error": error}), status_code

        stats = database.get_stats(conn)
        return (
            jsonify(
                {
                    "message": f"Book issued to {student_name}.",
                    "book": book,
                    "stats": stats,
                }
            ),
            200,
        )

    @app.post("/api/books/<int:book_id>/return")
    def return_book(book_id: int):
        """Return an issued book back to the library."""
        conn = get_db()
        book, error, status_code = database.return_book(conn, book_id)
        if error:
            return jsonify({"error": error}), status_code

        stats = database.get_stats(conn)
        return (
            jsonify(
                {
                    "message": "Book returned successfully.",
                    "book": book,
                    "stats": stats,
                }
            ),
            200,
        )

    @app.delete("/api/books/<int:book_id>")
    def delete_book(book_id: int):
        """Delete a book from the library catalog."""
        conn = get_db()
        deleted = database.delete_book(conn, book_id)
        if not deleted:
            return jsonify({"error": "Book not found."}), 404

        stats = database.get_stats(conn)
        return (
            jsonify(
                {
                    "message": "Book deleted successfully.",
                    "stats": stats,
                }
            ),
            200,
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
