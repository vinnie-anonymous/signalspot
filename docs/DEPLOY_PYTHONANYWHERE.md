# Deploying SignalSpot on PythonAnywhere (free)

Why this host: a free account keeps files on a persistent disk, so the SQLite database and your demo data survive. (Free hosts like Render wipe local SQLite files whenever the app restarts.)
Know the limits: one web app, a free web app expires after about a month unless you press the extend button on the Web tab, and free accounts have only 512 MiB of disk. Check the current terms on pythonanywhere.com before relying on them.

## Part 1: Put the project on GitHub (also gives you the "repository link" for submission)
1. Create a free account at github.com and a **new empty repository** named `signalspot` (no README).
2. In your project folder:
```powershell
git init
git add .
git commit -m "SignalSpot: complete project"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/signalspot.git
git push -u origin main
```
3. Check on github.com that `static/media/hero-network.mp4` and `manage.py` are there, and that `db.sqlite3` and `venv/` are NOT (the `.gitignore` handles this).

## Part 2: Create the web app on PythonAnywhere
1. Sign up for a free "Beginner" account at pythonanywhere.com. **Your username becomes your address** (`USERNAME.pythonanywhere.com`).
2. Open a **Bash console** (Consoles tab) and run:
```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/signalspot.git
cd signalspot
mkvirtualenv venv --python=python3.12
pip install -r requirements.txt
```
(If `python3.12` is not offered, use the newest 3.12 or 3.13 available and use the same version in step 4. Do NOT install `tools/requirements.txt` on the server.)
3. Still in the console (the live site starts empty: add your real data afterwards, see `docs/REAL_DATA.md`):
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
```
4. **Web tab → Add a new web app → Manual configuration** (not "Django") → the same Python version as your virtualenv.
5. On the Web tab set:
   - **Source code:** `/home/USERNAME/signalspot`
   - **Virtualenv:** `/home/USERNAME/.virtualenvs/venv`
   - **Static files:** URL `/static/` → Directory `/home/USERNAME/signalspot/staticfiles`
   - Switch **Force HTTPS** on
6. Click the **WSGI configuration file** link, delete everything in it, and paste this (replace USERNAME and the secret):
```python
import os, sys

path = '/home/USERNAME/signalspot'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['SECRET_KEY'] = 'PASTE-A-LONG-RANDOM-STRING'
os.environ['DEBUG'] = '0'
os.environ['ALLOWED_HOSTS'] = 'USERNAME.pythonanywhere.com'
os.environ['CSRF_TRUSTED_ORIGINS'] = 'https://USERNAME.pythonanywhere.com'
os.environ['SECURE_SSL_REDIRECT'] = '0'   # the Web tab's Force HTTPS does the redirect
os.environ['TIME_ZONE'] = 'Africa/Nairobi'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```
Make a secret key with: `python -c "import secrets; print(secrets.token_urlsafe(50))"`
7. Press the green **Reload** button and open `https://USERNAME.pythonanywhere.com`.

## Updating the site later
In a Bash console: `cd ~/signalspot && git pull && python manage.py migrate && python manage.py collectstatic --noinput`, then Reload on the Web tab.

## Keep it alive
Open the Web tab before the expiry date and press the extend button. Do this again after the evaluation if the link must stay live.

## Troubleshooting
- **Error page / 500:** Web tab → *Error log*. The last lines say what failed.
- **DisallowedHost:** `ALLOWED_HOSTS` in the WSGI file does not match your address exactly.
- **CSRF 403 on forms:** check `CSRF_TRUSTED_ORIGINS` starts with `https://`.
- **No styling or video:** check the Static files mapping and that you ran `collectstatic` and Reload.
- **Redirect loop:** keep `SECURE_SSL_REDIRECT` at `0` in the WSGI file.
- **No module named ...:** the virtualenv path on the Web tab is wrong, or `pip install -r requirements.txt` was not run inside it.

## Final checks on the live site
Sign up, add a spot, submit a report (confetti!), open the map, test on your phone, log into `/admin/`. Then take your screenshots and copy the live link into your submission.
