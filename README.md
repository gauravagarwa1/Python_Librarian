# Campus Library Desk — upgraded version

## Stack
Python Flask, SQLite, HTML, CSS, Bootstrap 5, Bootstrap Icons, JavaScript and Chart.js.

## Run on Windows
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Demo accounts
- Student: `student1` / `student123`
- Student: `student2` / `student123`
- Librarian: `librarian` / `admin123`

## Features
- Role-based student and librarian login with Flask sessions.
- Three failed password attempts trigger a five-minute lock.
- Responsive sidebar, dashboard cards and interactive catalogue search.
- Student dashboard with active loans, overdue status and return-date selector.
- Student dashboard retains completed loan history and displays the saved fine after return.
- Fine preview updates when the student changes the return date.
- Fine is Rs. 2 per overdue day, capped at Rs. 50 per book.
- Librarian dashboard with live counts and a circulation doughnut chart.
- Librarian can edit issue and due dates for corrections and overdue-fine demonstration.
- Students cannot edit issue or due dates; issue due date is automatically seven days after issue.
- Maximum three active books per student; no duplicate active issue; available copies are updated.

## How to demonstrate late fine
1. Login as `student1` and issue a book.
2. Logout and login as `librarian`.
3. In Book circulation, click **Edit dates** for that active loan.
4. Set the issue date to a date in the past and set the due date to a date before today.
5. Save the dates and log out.
6. Login again as `student1`. The book should show **Overdue**.
7. Select today's date as the return date. The fine preview shows the amount.
8. Confirm return. The final fine is saved in the database.

The date editor is a librarian-only administrative/testing control. In normal use, students cannot change the automatically assigned due date.

## Reset demo database
Stop the server, delete `library.db`, then run `python app.py` again. The demo database will be recreated.
