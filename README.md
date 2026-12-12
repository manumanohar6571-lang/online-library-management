# Online Library Management System (LibraDesk)

A beginner-friendly DevOps Mini Project built with **Python Flask**, **HTML**, **CSS**, **JavaScript**, **SQLite**, and **Pytest**, complete with **Docker** containerization and a **GitHub Actions CI** pipeline.

---

## Features

- **Modern Library Dashboard**: Clean navy blue, white, and teal responsive UI with a sidebar and live statistic cards.
- **Book Management**: Add new books with title, author, and category, and delete books from the catalog.
- **Book Availability & Filtering**: View all books, filter by **Available** or **Issued** status, and filter by category.
- **Live Search**: Search books in real time by title or author.
- **Issue & Return Workflow**: Issue available books to students (recording student name and issue date) and return them with one click.
- **Live KPI Counters**: Displays Total Books, Available Books, and Issued Books dynamically.
- **Health Monitoring**: Includes a `/health` endpoint verifying application and SQLite database connectivity.

---

## Tech Stack

- **Backend**: Python 3, Flask, Gunicorn
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Database**: SQLite
- **Testing**: Pytest
- **DevOps**: Git, GitHub Actions CI, Docker

---

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions CI workflow (Pytest + Docker build)
├── static/
│   ├── css/
│   │   └── style.css       # Navy, white, and teal dashboard styles
│   └── js/
│       └── app.js          # Frontend API interactions & UI logic
├── templates/
│   └── index.html          # Main library dashboard template
├── tests/
│   ├── __init__.py
│   └── test_app.py         # Automated Pytest test suite
├── .dockerignore
├── .gitignore
├── app.py                  # Flask routes and application factory
├── database.py             # SQLite schema and query helpers
├── Dockerfile              # Container image definition
├── pytest.ini              # Pytest configuration
├── README.md               # Project documentation
└── requirements.txt        # Python dependencies
```

---

## Run Locally (Without Docker)

### 1. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the Flask Application

```bash
python app.py
```

Open your browser and visit:
- **Dashboard**: [http://127.0.0.1:5000](http://127.0.0.1:5000)
- **Health Endpoint**: [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health)

On first run, the app automatically creates `library.db` and seeds 6 sample books so you can explore the dashboard immediately.

---

## Run Automated Tests (Pytest)

Run the full Pytest suite from the project root:

```bash
pytest -v
```

Tests run against an isolated temporary SQLite database (`tmp_path`) so your local `library.db` data is never modified.

---

## Run with Docker

### 1. Build the Docker Image

```bash
docker build -t online-library-management .
```

### 2. Run the Container

```bash
docker run -d -p 5000:5000 --name library-app online-library-management
```

To persist SQLite data across container restarts:

```bash
docker run -d -p 5000:5000 -v library_data:/app/data --name library-app online-library-management
```

Check container status and visit [http://localhost:5000](http://localhost:5000).

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Render the library dashboard |
| `GET` | `/health` | Check application and SQLite database health |
| `GET` | `/api/books` | List books (supports `?q=`, `?status=`, `?category=`) |
| `POST` | `/api/books` | Add a new book (`title`, `author`, `category`) |
| `POST` | `/api/books/<id>/issue` | Issue an available book (`student_name`) |
| `POST` | `/api/books/<id>/return` | Return an issued book |
| `DELETE` | `/api/books/<id>` | Delete a book |

---

## Git & GitHub CI Setup

1. Initialize and push to your GitHub repository:
   ```bash
   git add .
   git commit -m "Initial commit: Online Library Management System"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. On every push or pull request to `main`/`master`, GitHub Actions (`.github/workflows/ci.yml`) automatically runs:
   - **Pytest** test suite
   - **Docker** image build verification
