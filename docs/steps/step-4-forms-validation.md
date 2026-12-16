# Step 4: Add-spot and report forms
**Files:** `spots/forms.py`, `spots/views.py` (`add_spot`, `add_report`), `templates/spots/spot_form.html`, `report_form.html`
**What it does:** Map-click location picker and "use my location". Validation: name length, coordinate ranges, duplicate spots, paid spots need price info, speed limits, and the **one report per user per spot per day** rule. Both views need login.
**Check:** Try submitting speed 99999 (rejected), then two reports on the same spot in one day (second rejected).
**Commit:** `git commit -am "Step 4: forms and validation"`
