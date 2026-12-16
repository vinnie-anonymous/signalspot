# Step 3: Authentication
**Files:** `accounts/forms.py`, `accounts/views.py`, `accounts/urls.py`, `templates/registration/*.html`
**What it does:** Signup (with unique email check, auto-login), login, logout (POST + CSRF). Navbar changes for logged-in users and staff.
**Check:** Create an account at `/accounts/signup/`, log out, log back in. Staff users see a "Moderation" link.
**Commit:** `git commit -am "Step 3: authentication"`
