# Step 7: Seed data, testing, deployment, report
**Files:** `spots/management/commands/seed_data.py`, `spots/tests.py`, `Procfile`, `build.sh`, `.env.example`, `docs/REPORT_TEMPLATE.md`

**Seed demo data:** `python manage.py seed_data --lat YOUR_LAT --lng YOUR_LNG --city "Your City"`
**Tests:** `python manage.py test` (44 tests: scoring, validation, auth, API, filters, moderation).

## Deploy
Recommended: PythonAnywhere. See `docs/DEPLOY_PYTHONANYWHERE.md` (persistent SQLite, step-by-step).

### Alternative: Render free tier (less suitable for this project)
Render's free web services have an ephemeral disk, so a SQLite database is lost on restart; use Render Postgres instead, but free Postgres databases expire 30 days after creation, and free services sleep after 15 minutes idle (about a minute to wake up).
1. Push the project to GitHub.
2. Render: New → PostgreSQL (free), copy its Internal Database URL.
3. Render: New → Web Service from your repo. Build command `./build.sh`, start command `gunicorn config.wsgi`.
4. Environment variables (see `.env.example`): `SECRET_KEY`, `DEBUG=0`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`.
5. In the Render shell: `python manage.py createsuperuser`, then `python manage.py seed_data --lat ... --lng ...`.
(PythonAnywhere also works: use SQLite, set `DEBUG=0` and your domain in `ALLOWED_HOSTS`.)

## Final checklist
- [ ] Tests pass, live link works, admin account ready for reviewers
- [ ] 6-8 screenshots (home, list with filters, detail, map, add spot, report form, admin)
- [ ] PDF report written from `docs/REPORT_TEMPLATE.md`
- [ ] Repository organised, README present, AI tools/tutorials acknowledged
