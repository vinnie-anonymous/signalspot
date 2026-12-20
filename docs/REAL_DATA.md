# Replacing the demo data with your own data

## 1. Delete the demo data (keeps your own account and anything you added)
```powershell
python manage.py clear_demo_data
```
It shows what it will delete and asks you to type `yes`. (Use `--yes` to skip the question.)
It removes only the 10 demo spots from `seed_data` (their address ends with "(demo data)") and the 5 demo users
amina, brian, chloe, dawood and elena. **Do this before deploying**: their password (`demo12345`) is written in the README.

Alternative without the command: in `/admin/`, open Spots, search "demo data", select all, choose "Delete selected"; then delete the five demo users under Users.

## 2. Add real data
Use real places and real speed tests so the app is honest and useful.
1. Log in with **your own account** (sign up on the site, not the demo users).
2. **+ Add a spot**: name, type, address, click the map to place the pin (or "Use my location" while you are there), free/paid, outlets.
3. At the spot, connect to its WiFi, run a speed test (fast.com or speedtest.net) and press **Report speed** with the real numbers.
4. Aim for 8 to 12 spots, with 3 or more reports each so they get a score.

A spot gets a reliability score once it has **3 reports from the last 30 days**. The same user can report a spot only once per day, so get the 3 reports by:
- asking friends or classmates to create their own accounts and send real reports from their own tests, and/or
- visiting again on different days.
Do not invent numbers. Say in your report that the data was collected by you and others using real speed tests.

## 3. Mark the places you visited as verified
Log in with your admin account, open the spot's page and press **✔ Mark as verified**. Only do this for places you really checked in person. See `docs/steps/verified-badge.md`.

## 4. The live site has its own database
Your local `db.sqlite3` is not uploaded to GitHub. After deploying, the live site starts empty, so repeat step 2 on the live site (the PythonAnywhere guide no longer runs `seed_data`).
If you would rather copy your local data: `python manage.py dumpdata auth.user spots --indent 2 > data.json` locally, upload the file (never commit it to GitHub, it contains password hashes), then `python manage.py loaddata data.json` on the server.
