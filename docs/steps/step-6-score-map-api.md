# Step 6: Reliability score, map and JSON API
**Files:** `spots/models.py` (`Spot.reliability`), `spots/views.py` (`map_view`, `spots_api`), `templates/spots/map.html`
**What it does:** Time-weighted score (see README), colour-coded Leaflet markers, live filters, and `/api/spots/` returning JSON (supports the same filters as the list page).
**Check:** `/spots/map/` and `/api/spots/?price=free`
**Commit:** `git commit -am "Step 6: score, map, API"`
