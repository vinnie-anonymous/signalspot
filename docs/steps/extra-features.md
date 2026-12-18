# Extra features (added after Step 7)

## 1. Sort by distance
**Files:** `spots/utils.py` (`haversine_km`), `spots/views.py` (`_parse_coords`, `spot_list`), `templates/spots/spot_list.html`, `_card.html`
**How it works:** The browser's Geolocation API gives the visitor's lat/lng (only after they allow it). The list page sends them in the URL (`?sort=distance&lat=..&lng=..`). The server measures the distance to each spot with the haversine formula and sorts nearest first. Cards show "📍 X km away". If location is missing or invalid, it falls back to "fastest first" with a message.

## 2. "Report as outdated" button
**Files:** `spots/models.py` (`OutdatedFlag`, `Spot.is_possibly_outdated`), `spots/views.py` (`flag_outdated`), `spots/admin.py`, migration `0002_outdatedflag`
**Rule:** One flag per user per spot. When 3 or more flags exist since the spot's latest report, the spot gets a "⚠ Possibly outdated" badge (list, detail page, map popup). A new speed report clears the doubt. The threshold is `OUTDATED_FLAG_THRESHOLD` in `models.py`. Admins see flag counts in the Spots table.

## 3. Speed-over-time chart
**Files:** `spots/views.py` (`_chart_data`), `templates/spots/spot_detail.html` (Chart.js via CDN)
**How it works:** Reports from the last 60 days are grouped by day and averaged (download and upload). The chart appears once reports exist on at least 2 different days.

## Update an existing database
After copying the new files, run `python manage.py migrate` (adds the flags table; existing data is kept).
Re-running `python manage.py seed_data --lat=-1.2921 --lng=36.8219 --city Nairobi` is safe. It adds 3 demo flags to "Riverside Cafe" so you can see the warning badge.
