# run_app.py (Final Version with PyWebView)
import os
import sys
import threading
import webview  # <--- NEW LIBRARY
from datetime import date
from waitress import serve
from django.core.wsgi import get_wsgi_application
from django.core.management import call_command
from apscheduler.schedulers.background import BackgroundScheduler

# 1. SETUP DJANGO
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'printers.settings') 
import django
django.setup() 
application = get_wsgi_application()

# 2. BACKUP LOGIC (Kept from before)
def daily_backup_check():
    today = date.today()
    if today.day == 1 or today.day == 15:
        try:
            call_command('dbbackup', verbosity=1) 
        except Exception:
            pass

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(daily_backup_check, trigger='cron', hour=3, minute=0)
    scheduler.start()

# 3. SERVER LOGIC
def start_server():
    # Start Waitress in a separate thread so it doesn't block the UI
    serve(application, host='127.0.0.1', port=8000, threads=6)

if __name__ == '__main__':
    start_scheduler()
    
    # Run the server in a background thread
    t = threading.Thread(target=start_server)
    t.daemon = True
    t.start()
    
    # 4. START THE GUI WINDOW
    # This creates a dedicated window (not a browser tab)
    # Note the trailing slash on /admin/ to fix the 404 error
    webview.create_window('3D Shop ERP', 'http://127.0.0.1:8000/admin/')
    webview.start()