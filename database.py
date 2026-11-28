import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

DATABASE = Path(__file__).with_name("library.db")


def get_db():
    """Open a database connection and return rows by column name."""
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """Create tables and insert demo accounts/books on first run."""
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'librarian')),
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            total_copies INTEGER NOT NULL,
            available_copies INTEGER NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            fine INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(book_id) REFERENCES books(id)
        )
    """)

    # Demo users are inserted only if they do not already exist.
    demo_users = [
        ("student1", generate_password_hash("student123"), "Aarav Sharma", "student"),
        ("student2", generate_password_hash("student123"), "Priya Singh", "student"),
        ("librarian", generate_password_hash("admin123"), "Library Administrator", "librarian"),
    ]
    for user in demo_users:
        db.execute("""
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        """, user)

    demo_books = [
        ("B001", "Python Programming", "Reema Thareja", 5, 5),
        ("B002", "Let Us C", "Yashavant Kanetkar", 4, 4),
        ("B003", "Database System Concepts", "Abraham Silberschatz", 3, 3),
        ("B004", "Computer Networks", "Andrew S. Tanenbaum", 2, 2),
        ("B005", "Introduction to Algorithms", "Thomas H. Cormen", 0, 0),
        ("B006", "Clean Code", "Robert C. Martin", 2, 2),
    ]
    for book in demo_books:
        db.execute("""
            INSERT OR IGNORE INTO books
                (book_id, title, author, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?)
        """, book)

    db.commit()
    db.close()
