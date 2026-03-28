# 3D Printer ERP System

Django-based ERP for a 3D printing shop (Abaad 3D Printing). It manages inventory, orders/print jobs, invoices/expenses, printers, and employees through the Django admin (Jazzmin).

**Tech Stack**
- Python
- Django 4.2.11
- SQLite
- django-jazzmin
- django-dbbackup
- WhiteNoise
- Waitress
- PyWebView
- APScheduler

**Quick Start (Dev)**
1. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install django==4.2.11 django-jazzmin django-dbbackup whitenoise waitress pywebview apscheduler
```

2. Run migrations and create an admin user:

```powershell
python manage.py migrate
python manage.py createsuperuser
```

3. Start the dev server:

```powershell
python manage.py runserver
```

Then open `http://127.0.0.1:8000/admin/`.

**Desktop App**
Run the local desktop app (PyWebView + Waitress):

```powershell
python run_app.py
```

**Notes**
- Dev DB: `db.sqlite3`
- Packaged app DB: `%APPDATA%\SolarERP_Data\db.sqlite3`
- Automated backups (1st and 15th at 03:00) are configured via `django-dbbackup` to `C:\Backups\3D_ERP\` (see `run_app.py`).
- For production, move `SECRET_KEY` to an environment variable and set `DEBUG=False`.

**Build (Optional)**
If you use PyInstaller:

```powershell
pyinstaller 3D_Shop_ERP.spec
```
