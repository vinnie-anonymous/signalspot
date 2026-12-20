# "Verified place" badge

**Files:** `spots/models.py` (`is_verified`, `verified_at`, `verified_by`, `set_verified`), `spots/admin.py`, `spots/views.py` (`toggle_verified`), `templates/spots/_card.html`, `spot_detail.html`, `spot_list.html`, `map.html`, migration `0003`

## What it means
A **Verified place** is a spot an admin has checked in person (it exists, the pin is right, the free/paid and outlet details are true). It is separate from the reliability score, which comes from user speed reports.
To avoid confusion, the score label for spots with fewer than 3 recent reports is now **"Unrated"** (it used to say "Unverified").

## How an admin verifies a place
- **On the site:** log in with your admin account, open the spot's page and press **✔ Mark as verified**. Only staff see this button, and the server refuses anyone else (HTTP 403).
- **In `/admin/`:** tick spots, choose "Mark selected spots as verified". Or tick "Is verified" on a spot's edit page.
Either way the app records who verified it and when.

## Where it shows
Green "✔ Verified place" badge on cards and the spot page (with "checked in person by NAME on DATE"), a tick in the map side list, a line in the map popup, a "✔ Verified places only" filter on Browse and the map, and a `verified` field in `/api/spots/`.

## Update an existing database
Copy the new files, then run `python manage.py migrate` (adds three columns; existing data is kept).
