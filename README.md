# Campus Library Desk

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Bootstrap](https://img.shields.io/badge/UI-Bootstrap%205-7952B3?logo=bootstrap&logoColor=white)

Campus Library Desk is a Flask-based college library application with separate student and librarian workflows. Students can browse the catalogue, issue and return books, and view their active loans and fines. Librarians can monitor circulation and correct loan dates for administrative/testing purposes.

## Features

### Student workspace
- Login-protected student dashboard.
- Searchable book catalogue with available-copy counts.
- Maximum of **three active books** per student.
- No duplicate active issue of the same book by the same student.
- Due date is assigned automatically as **seven days after issue**.
- Active loans show overdue status and a fine preview.
- Returned loans remain visible in the student's history with the final saved fine.

### Librarian workspace
- Separate librarian dashboard with circulation metrics.
- Overview of total books, copies, available copies, students, active issues, and overdue loans.
- Circulation chart using Chart.js.
- Librarian-only issue-date and due-date correction control for demonstrations and administrative corrections.

### Fine and circulation rules

| Rule | Behaviour |
| --- | --- |
| Active-book limit | 3 books per student |
| Standard loan period | 7 days |
| Late fine | ₹2 per overdue day |
| Fine cap | ₹50 per book |
| Failed login attempts | 3 incorrect attempts |
| Temporary lock | 5 minutes after the third failed attempt |

Fine calculation:

`fine = min(overdue_days × ₹2, ₹50)`

The student return flow rejects dates before the issue date and dates in the future. The application recalculates the fine from the selected valid return date and stores the fine when the book is returned.

## Technology

| Layer | Technology |
| --- | --- |
| Backend | Python, Flask |
| Database | SQLite |
| Frontend | HTML templates, CSS, JavaScript, Bootstrap 5 |
| Charts | Chart.js |
| Authentication | Flask sessions, Werkzeug password hashes |

## Application flow

```mermaid
flowchart TD
    A[Login page] --> B{Role}
    B -->|Student| C[Student dashboard]
    B -->|Librarian| D[Librarian dashboard]
    C --> E[Catalogue and issue/return]
    D --> F[Circulation and loan-date management]
    E --> G[(SQLite: users, books, loans)]
    F --> G
```

## Run locally

**Requirements:** Python 3.10+ and pip.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**. The application initializes the SQLite database and inserts the demo users and starter book catalogue when they are missing. The generated `library.db` file is local runtime data and is intentionally excluded from version control.

## Demo accounts

The database initialization code seeds the following local demonstration accounts:

| Role | Username | Password |
| --- | --- | --- |
| Student | `student1` | `student123` |
| Student | `student2` | `student123` |
| Librarian | `librarian` | `admin123` |

These are public demo credentials, not private accounts. Use them only on a local copy of this project. Do not reuse these passwords on any other service.

## Project structure

```text
.
├── app.py                         # Flask routes, role checks, issuing, returns, and fines
├── database.py                    # SQLite schema and starter records
├── requirements.txt
├── static/
│   ├── app.js                     # Browser interactions and chart setup
│   └── style.css                  # Application styling
└── templates/
    ├── base.html
    ├── books.html
    ├── librarian_dashboard.html
    ├── login.html
    └── student_dashboard.html
```

## Browser screenshots

These screenshots were captured from the Flask app running in a temporary CI environment using the repository's actual templates. The student dashboard capture uses a demo account and a sample book issue created in that temporary database.

**Login**

![Campus Library Desk login](docs/screenshots/01-library-login.png)

**Book catalogue**

![Campus Library Desk book catalogue](docs/screenshots/02-book-catalogue.png)

**Student dashboard**

![Campus Library Desk student dashboard](docs/screenshots/03-student-dashboard.png)

**Librarian dashboard**

![Campus Library Desk librarian dashboard](docs/screenshots/04-librarian-dashboard.png)

## Important security note

This code is an educational project. Before any deployment beyond a local demonstration:
- Replace the development `SECRET_KEY` in `app.py` with a strong environment-provided secret.
- Turn off Flask debug mode and use a production WSGI server.
- Replace or remove the publicly known demo credentials.
- Review session, CSRF, and access-control behaviour for the intended deployment.

## Repository

[Browse Campus Library Desk source code](https://github.com/gauravagarwa1/Python_Librarian)
