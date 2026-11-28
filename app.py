from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-before-deployment"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)

init_db()


def login_required(view):
    """Protect pages that require an authenticated user."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def role_required(required_role):
    """Protect pages and actions by user role."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if session.get("role") != required_role:
                flash("You are not authorised to perform that action.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped_view
    return decorator


@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

        if not user:
            flash("Incorrect username or password.", "danger")
        else:
            if user["locked_until"]:
                locked_until = datetime.fromisoformat(user["locked_until"])
                if datetime.now() < locked_until:
                    remaining = max(1, int((locked_until - datetime.now()).total_seconds() // 60) + 1)
                    flash(f"Account temporarily locked. Try again in about {remaining} minute(s).", "danger")
                    db.close()
                    return render_template("login.html")
                db.execute(
                    "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                    (user["id"],)
                )
                db.commit()
                user = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()

            if check_password_hash(user["password_hash"], password):
                db.execute(
                    "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                    (user["id"],)
                )
                db.commit()
                session.clear()
                session.permanent = True
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["full_name"] = user["full_name"]
                session["role"] = user["role"]
                db.close()
                return redirect(url_for("dashboard"))
            else:
                attempts = user["failed_attempts"] + 1
                locked_until = None
                if attempts >= 3:
                    locked_until = (datetime.now() + timedelta(minutes=5)).isoformat(timespec="seconds")
                    attempts = 3
                db.execute(
                    "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                    (attempts, locked_until, user["id"])
                )
                db.commit()
                if locked_until:
                    flash("Three incorrect attempts. Your account is locked for 5 minutes.", "danger")
                else:
                    flash(f"Incorrect username or password. {3 - attempts} attempt(s) remaining.", "danger")
        db.close()

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    return redirect(url_for("librarian_dashboard" if session["role"] == "librarian" else "student_dashboard"))


@app.route("/books")
@login_required
def books():
    db = get_db()
    all_books = db.execute("SELECT * FROM books ORDER BY title").fetchall()
    db.close()
    return render_template("books.html", books=all_books)


@app.route("/student")
@role_required("student")
def student_dashboard():
    db = get_db()
    today = date.today()
    loans = db.execute("""
        SELECT loans.id AS loan_id, books.book_id, books.title, books.author,
               loans.issue_date, loans.due_date
        FROM loans
        JOIN books ON books.id = loans.book_id
        WHERE loans.student_id = ? AND loans.return_date IS NULL
        ORDER BY loans.due_date
    """, (session["user_id"],)).fetchall()
    returned_loans = db.execute("""
        SELECT loans.id AS loan_id, books.book_id, books.title, books.author,
               loans.issue_date, loans.due_date, loans.return_date, loans.fine
        FROM loans
        JOIN books ON books.id = loans.book_id
        WHERE loans.student_id = ? AND loans.return_date IS NOT NULL
        ORDER BY loans.return_date DESC, loans.id DESC
    """, (session["user_id"],)).fetchall()
    db.close()

    current_loans = []
    for loan in loans:
        item = dict(loan)
        due = date.fromisoformat(item["due_date"])
        item["overdue"] = due < today
        item["late_days"] = max(0, (today - due).days)
        item["fine_today"] = min(item["late_days"] * 2, 50)
        current_loans.append(item)

    completed_loans = []
    for loan in returned_loans:
        item = dict(loan)
        due = date.fromisoformat(item["due_date"])
        returned = date.fromisoformat(item["return_date"])
        item["late_days"] = max(0, (returned - due).days)
        completed_loans.append(item)

    return render_template(
        "student_dashboard.html",
        loans=current_loans,
        returned_loans=completed_loans,
        today=today.isoformat()
    )


@app.route("/issue/<int:book_id>", methods=["POST"])
@role_required("student")
def issue_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()

    if not book:
        flash("Book not found.", "danger")
    else:
        active_count = db.execute(
            "SELECT COUNT(*) AS total FROM loans WHERE student_id = ? AND return_date IS NULL",
            (session["user_id"],)
        ).fetchone()["total"]

        duplicate = db.execute("""
            SELECT id FROM loans
            WHERE student_id = ? AND book_id = ? AND return_date IS NULL
        """, (session["user_id"], book_id)).fetchone()

        if active_count >= 3:
            flash("You can borrow a maximum of 3 books at a time.", "danger")
        elif book["available_copies"] <= 0:
            flash("This book is currently not available.", "danger")
        elif duplicate:
            flash("You already have this book issued.", "warning")
        else:
            issue_date = date.today()
            due_date = issue_date + timedelta(days=7)
            db.execute("""
                INSERT INTO loans (student_id, book_id, issue_date, due_date)
                VALUES (?, ?, ?, ?)
            """, (session["user_id"], book_id, issue_date.isoformat(), due_date.isoformat()))
            db.execute(
                "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
                (book_id,)
            )
            db.commit()
            flash(f"Book issued successfully. Due date: {due_date.strftime('%d %b %Y')}.", "success")

    db.close()
    return redirect(url_for("books"))


@app.route("/return/<int:loan_id>", methods=["POST"])
@role_required("student")
def return_book(loan_id):
    return_text = request.form.get("return_date", "").strip()
    try:
        return_date = date.fromisoformat(return_text)
    except ValueError:
        flash("Please select a valid return date.", "danger")
        return redirect(url_for("student_dashboard"))

    db = get_db()
    loan = db.execute("""
        SELECT * FROM loans
        WHERE id = ? AND student_id = ? AND return_date IS NULL
    """, (loan_id, session["user_id"])).fetchone()

    if not loan:
        flash("Active issued book not found.", "danger")
        db.close()
        return redirect(url_for("student_dashboard"))

    issue_date = date.fromisoformat(loan["issue_date"])
    due_date = date.fromisoformat(loan["due_date"])

    # A student can select any return date up to today.
    if return_date < issue_date:
        flash("Return date cannot be earlier than the issue date.", "danger")
        db.close()
        return redirect(url_for("student_dashboard"))
    if return_date > date.today():
        flash("Return date cannot be in the future.", "danger")
        db.close()
        return redirect(url_for("student_dashboard"))

    late_days = max(0, (return_date - due_date).days)
    fine = min(late_days * 2, 50)

    db.execute(
        "UPDATE loans SET return_date = ?, fine = ? WHERE id = ?",
        (return_date.isoformat(), fine, loan_id)
    )
    db.execute(
        "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
        (loan["book_id"],)
    )
    db.commit()
    db.close()

    flash(f"Book returned successfully. Late days: {late_days}. Fine: Rs. {fine}.", "success")
    return redirect(url_for("student_dashboard"))


@app.route("/librarian")
@role_required("librarian")
def librarian_dashboard():
    db = get_db()
    issued_books = db.execute("""
        SELECT loans.id, users.full_name AS student_name, users.username,
               books.book_id, books.title, books.author,
               loans.issue_date, loans.due_date
        FROM loans
        JOIN users ON users.id = loans.student_id
        JOIN books ON books.id = loans.book_id
        WHERE loans.return_date IS NULL
        ORDER BY loans.due_date
    """).fetchall()

    total_books = db.execute("SELECT COUNT(*) AS n FROM books").fetchone()["n"]
    total_copies = db.execute("SELECT COALESCE(SUM(total_copies), 0) AS n FROM books").fetchone()["n"]
    available_copies = db.execute("SELECT COALESCE(SUM(available_copies), 0) AS n FROM books").fetchone()["n"]
    total_students = db.execute("SELECT COUNT(*) AS n FROM users WHERE role = 'student'").fetchone()["n"]
    total_issued = len(issued_books)
    today = date.today()

    records = []
    overdue_count = 0
    for row in issued_books:
        item = dict(row)
        item["overdue"] = date.fromisoformat(item["due_date"]) < today
        if item["overdue"]:
            overdue_count += 1
        records.append(item)

    db.close()
    return render_template(
        "librarian_dashboard.html",
        issued_books=records,
        today=today.isoformat(),
        total_books=total_books,
        total_copies=total_copies,
        available_copies=available_copies,
        total_students=total_students,
        total_issued=total_issued,
        overdue_count=overdue_count,
        on_time_count=total_issued - overdue_count
    )


@app.route("/librarian/loan/<int:loan_id>/dates", methods=["POST"])
@role_required("librarian")
def update_loan_dates(loan_id):
    """Librarian-only date editor, useful for corrections and overdue testing."""
    issue_text = request.form.get("issue_date", "").strip()
    due_text = request.form.get("due_date", "").strip()

    try:
        issue_date = date.fromisoformat(issue_text)
        due_date = date.fromisoformat(due_text)
    except ValueError:
        flash("Please enter valid issue and due dates.", "danger")
        return redirect(url_for("librarian_dashboard"))

    if due_date < issue_date:
        flash("Due date cannot be earlier than issue date.", "danger")
        return redirect(url_for("librarian_dashboard"))

    db = get_db()
    loan = db.execute(
        "SELECT id FROM loans WHERE id = ? AND return_date IS NULL",
        (loan_id,)
    ).fetchone()

    if not loan:
        flash("Active loan not found. Returned loans cannot be edited here.", "danger")
    else:
        db.execute(
            "UPDATE loans SET issue_date = ?, due_date = ? WHERE id = ?",
            (issue_date.isoformat(), due_date.isoformat(), loan_id)
        )
        db.commit()
        flash("Issue date and due date updated successfully.", "success")

    db.close()
    return redirect(url_for("librarian_dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
