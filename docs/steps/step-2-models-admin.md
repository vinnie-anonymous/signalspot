# Step 2: Models, migrations, admin moderation
**Files:** `spots/models.py`, `spots/admin.py`, `spots/migrations/`
**What it does:** `Spot` and `Report` models with validators (lat/lng ranges, speed 0.1-1000 Mbps, rating 1-5). Admin has filters, search, inline reports, and "approve/hide" actions for spam.
**Check:** `python manage.py migrate`, `createsuperuser`, open `/admin/`, add a spot and a report.
**Commit:** `git commit -am "Step 2: models and admin"`
