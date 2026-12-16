# SignalSpot: find WiFi you can rely on

A Django web app where people find, add and report speeds for WiFi spots (cafes, libraries, campuses, co-working spaces).
Built for the TechWave Developers Independent Project Assignment (Full-Stack).

**Stack:** Django · Bootstrap 5 · Leaflet + OpenStreetMap · SQLite (dev) / PostgreSQL (production)

## Run it locally

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data --lat YOUR_LAT --lng YOUR_LNG --city "Your City"   # demo data
python manage.py runserver
```

Open http://127.0.0.1:8000/ . Admin/moderation panel: http://127.0.0.1:8000/admin/
Demo users created by `seed_data`: amina, brian, chloe, dawood, elena (password `demo12345`).

Find your city's coordinates by right-clicking a spot on OpenStreetMap or Google Maps.

## Run the tests

```bash
python manage.py test
```

## Features
- Sign up / log in / log out (Django auth, hashed passwords)
- Add a WiFi spot by clicking the map or using your location
- Report download/upload speed and a 1-5 rating (one report per user per spot per day)
- Browse with filters: search, type, free/paid, outlets, minimum speed, sort
- Reliability score (0-100) with labels: Excellent / Good / Fair / Poor / Unverified
- Leaflet map with colour-coded markers, fed by a JSON endpoint (`/api/spots/`)
- Moderation via Django admin: hide or delete spam spots and reports

## Reliability score (the core idea)
1. Use reports from the last 30 days only.
2. Weight each report: `1 / (1 + age_in_days / 10)`, so newer reports count more.
3. Weighted average download speed and rating.
4. `score = min(avg_download / 50, 1) × 60 + (avg_rating / 5) × 40`
5. Fewer than 3 recent reports gives "Unverified".

The constants live at the top of `spots/models.py`.

## Project layout
```
config/      settings, urls, wsgi
accounts/    signup form + auth urls
spots/       models, forms, views, admin, tests, seed_data command
templates/   base, home, spots/*, registration/*
static/css/  custom styles
docs/        step-by-step build guide and report template
```

## Security notes
Password hashing (Django), CSRF protection on every form, ORM queries (no raw SQL, so no SQL injection),
server-side validation (coordinate ranges, speed limits, duplicate spots), login required to add data,
staff-only moderation, secrets and debug mode read from environment variables.
