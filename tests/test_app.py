"""Automated Pytest suite for the Online Library Management System."""

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    """Create a Flask test client backed by a fresh temporary SQLite database."""
    db_file = tmp_path / "test_library.db"
    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_file),
            "SEED_DATA": False,
        }
    )
    with flask_app.test_client() as test_client:
        yield test_client


def _add_book(client, title="Clean Code", author="Robert C. Martin", category="Software Engineering"):
    return client.post(
        "/api/books",
        json={"title": title, "author": author, "category": category},
    )


def test_dashboard_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Online Library Management System" in response.data
    assert b"LibraDesk" in response.data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["stats"] == {"total": 0, "available": 0, "issued": 0}


def test_add_book_success_and_stats(client):
    response = _add_book(client, "The Phoenix Project", "Gene Kim", "DevOps")
    assert response.status_code == 201
    data = response.get_json()
    assert data["book"]["title"] == "The Phoenix Project"
    assert data["book"]["author"] == "Gene Kim"
    assert data["book"]["category"] == "DevOps"
    assert data["book"]["status"] == "available"
    assert data["stats"] == {"total": 1, "available": 1, "issued": 0}


def test_add_book_validation_error(client):
    response = client.post(
        "/api/books",
        json={"title": "   ", "author": "Someone", "category": "DevOps"},
    )
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_search_books_by_title_and_author(client):
    _add_book(client, "Clean Code", "Robert C. Martin", "Software Engineering")
    _add_book(client, "Python Crash Course", "Eric Matthes", "Programming")
    _add_book(client, "Site Reliability Engineering", "Betsy Beyer", "DevOps")

    by_title = client.get("/api/books?q=python").get_json()
    assert len(by_title["books"]) == 1
    assert by_title["books"][0]["title"] == "Python Crash Course"

    by_author = client.get("/api/books?q=martin").get_json()
    assert len(by_author["books"]) == 1
    assert by_author["books"][0]["author"] == "Robert C. Martin"


def test_issue_and_return_book_flow(client):
    created = _add_book(client, "Designing Data-Intensive Applications", "Martin Kleppmann", "Databases").get_json()
    book_id = created["book"]["id"]

    # Issue book
    issue_res = client.post(
        f"/api/books/{book_id}/issue",
        json={"student_name": "Ananya Verma"},
    )
    assert issue_res.status_code == 200
    issue_data = issue_res.get_json()
    assert issue_data["book"]["status"] == "issued"
    assert issue_data["book"]["issued_to"] == "Ananya Verma"
    assert issue_data["stats"] == {"total": 1, "available": 0, "issued": 1}

    # Cannot issue an already issued book
    duplicate_issue = client.post(
        f"/api/books/{book_id}/issue",
        json={"student_name": "Rahul Mehta"},
    )
    assert duplicate_issue.status_code == 409

    # Return book
    return_res = client.post(f"/api/books/{book_id}/return")
    assert return_res.status_code == 200
    return_data = return_res.get_json()
    assert return_data["book"]["status"] == "available"
    assert return_data["book"]["issued_to"] is None
    assert return_data["stats"] == {"total": 1, "available": 1, "issued": 0}

    # Cannot return an already available book
    duplicate_return = client.post(f"/api/books/{book_id}/return")
    assert duplicate_return.status_code == 409


def test_issue_book_requires_student_name(client):
    created = _add_book(client).get_json()
    book_id = created["book"]["id"]

    res = client.post(f"/api/books/{book_id}/issue", json={"student_name": "  "})
    assert res.status_code == 400


def test_filter_available_and_issued_books(client):
    b1 = _add_book(client, "Book One", "Author A", "Tech").get_json()["book"]
    _add_book(client, "Book Two", "Author B", "Tech")
    client.post(f"/api/books/{b1['id']}/issue", json={"student_name": "Kiran Rao"})

    available = client.get("/api/books?status=available").get_json()
    issued = client.get("/api/books?status=issued").get_json()

    assert len(available["books"]) == 1
    assert available["books"][0]["title"] == "Book Two"
    assert len(issued["books"]) == 1
    assert issued["books"][0]["title"] == "Book One"
    assert available["stats"] == {"total": 2, "available": 1, "issued": 1}


def test_delete_book_and_not_found(client):
    created = _add_book(client, "Temporary Book", "Author X", "Misc").get_json()
    book_id = created["book"]["id"]

    delete_res = client.delete(f"/api/books/{book_id}")
    assert delete_res.status_code == 200
    assert delete_res.get_json()["stats"] == {"total": 0, "available": 0, "issued": 0}

    missing_res = client.delete(f"/api/books/{book_id}")
    assert missing_res.status_code == 404
