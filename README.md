# Banking Project

A banking management system built with Django, covering customers, bank accounts,
transactions, cards, credits, branches, employees, reporting, and a dashboard.

## Tech stack

- Django 6.0
- PostgreSQL (via `psycopg2-binary`) — SQLite for local development
- Bootstrap 5 with `django-crispy-forms`
- Reporting via `reportlab` and `openpyxl`

## Getting started

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate    # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env         # then edit values

# 4. Apply migrations
python manage.py migrate

# 5. Create an admin user
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver
```

## Apps

| App | Purpose |
| --- | --- |
| `accounts` | Authentication and user accounts |
| `customers` | Customer records |
| `bank_accounts` | Bank account management |
| `transactions` | Deposits, withdrawals, transfers |
| `cards` | Card management |
| `credits` | Loans and credit |
| `branches` | Bank branches |
| `employees` | Staff management |
| `reports` | Report generation (PDF/Excel) |
| `notifications` | User notifications |
| `dashboard` | Overview dashboard |

## Notes

`.env`, `db.sqlite3`, `media/`, and `backups/` are excluded from version control.
Copy `.env.example` to `.env` and set a secure `SECRET_KEY` before deploying.
