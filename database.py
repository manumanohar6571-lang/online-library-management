"""SQLite database helpers for the Online Library Management System."""

from contextlib import closing
from datetime import datetime, timezone
import os
import sqlite3


SAMPLE_BOOKS = [
    ("Clean Code", "Robert C. Martin", "Software Engineering", "available", None, None),
    ("The Pragmatic Programmer", "Andrew Hunt & David Thomas", "Software Engineering", "available", None, None),
    ("The Phoenix Project", "Gene Kim", "DevOps", "issued", "Aarav Sharma", "2026-12-10"),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "Databases", "available", None, None),
    ("Site Reliability Engineering", "Betsy Beyer et al.", "DevOps", "issued", "Priya Nair", "2026-12-11"),
    ("Python Crash Course", "Eric Matthes", "Programming", "available", None, None),
]


def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection configured with dictionary-like row access."""
    parent_dir = os.path.dirname(os.path.abspath(db_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str, seed: bool = False) -> None:
    """Initialize the books table and optionally seed sample books if empty."""
    with closing(get_connection(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'available' CHECK (status IN ('available', 'issued')),
                issued_to TEXT,
                issued_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        if seed:
            count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO books (title, author, category, status, issued_to, issued_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    SAMPLE_BOOKS,
                )
        conn.commit()


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    """Convert a sqlite3.Row object into a plain dictionary."""
    if row is None:
        return None
    return dict(row)


def get_stats(conn: sqlite3.Connection) -> dict[str, int]:
    """Return total, available, and issued book counts."""
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN status = 'available' THEN 1 ELSE 0 END), 0) AS available,
            COALESCE(SUM(CASE WHEN status = 'issued' THEN 1 ELSE 0 END), 0) AS issued
        FROM books
        """
    ).fetchone()
    return {
        "total": int(row["total"]),
        "available": int(row["available"]),
        "issued": int(row["issued"]),
    }


def list_books(
    conn: sqlite3.Connection,
    query: str = "",
    status: str = "all",
    category: str = "all",
) -> list[dict]:
    """Fetch books filtered by search text (title/author), status, and category."""
    clauses = []
    params: list[str] = []

    clean_query = query.strip()
    if clean_query:
        like_term = f"%{clean_query.lower()}%"
        clauses.append("(LOWER(title) LIKE ? OR LOWER(author) LIKE ?)")
        params.extend([like_term, like_term])

    clean_status = status.strip().lower()
    if clean_status in ("available", "issued"):
        clauses.append("status = ?")
        params.append(clean_status)

    clean_category = category.strip()
    if clean_category and clean_category.lower() != "all":
        clauses.append("LOWER(category) = ?")
        params.append(clean_category.lower())

    sql = "SELECT * FROM books"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id DESC"

    rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def list_categories(conn: sqlite3.Connection) -> list[str]:
    """Return distinct book categories sorted alphabetically."""
    rows = conn.execute(
        "SELECT DISTINCT category FROM books ORDER BY LOWER(category) ASC"
    ).fetchall()
    return [row["category"] for row in rows]


def get_book(conn: sqlite3.Connection, book_id: int) -> dict | None:
    """Fetch a single book by ID."""
    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return row_to_dict(row)


def create_book(
    conn: sqlite3.Connection, title: str, author: str, category: str
) -> dict:
    """Insert a new book into the database and return the created record."""
    cursor = conn.execute(
        """
        INSERT INTO books (title, author, category, status)
        VALUES (?, ?, ?, 'available')
        """,
        (title, author, category),
    )
    conn.commit()
    return get_book(conn, cursor.lastrowid)


def issue_book(
    conn: sqlite3.Connection, book_id: int, student_name: str
) -> tuple[dict | None, str | None, int]:
    """Issue an available book to a student. Returns (book, error_message, status_code)."""
    book = get_book(conn, book_id)
    if book is None:
        return None, "Book not found.", 404
    if book["status"] == "issued":
        return None, f"Book is already issued to {book['issued_to']}.", 409

    issued_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    conn.execute(
        """
        UPDATE books
        SET status = 'issued', issued_to = ?, issued_at = ?
        WHERE id = ?
        """,
        (student_name, issued_date, book_id),
    )
    conn.commit()
    return get_book(conn, book_id), None, 200


def return_book(
    conn: sqlite3.Connection, book_id: int
) -> tuple[dict | None, str | None, int]:
    """Return an issued book back to available status."""
    book = get_book(conn, book_id)
    if book is None:
        return None, "Book not found.", 404
    if book["status"] == "available":
        return None, "Book is already available.", 409

    conn.execute(
        """
        UPDATE books
        SET status = 'available', issued_to = NULL, issued_at = NULL
        WHERE id = ?
        """,
        (book_id,),
    )
    conn.commit()
    return get_book(conn, book_id), None, 200


def delete_book(conn: sqlite3.Connection, book_id: int) -> bool:
    """Delete a book by ID. Returns True if a row was deleted."""
    cursor = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    return cursor.rowcount > 0
