# SignalSpot: project report template
Write this in your own words and export it as PDF. Fill the prompts with what you actually did.

## 1. Project title and introduction
Name, department (Full-Stack), one paragraph on what SignalSpot is.

## 2. Problem statement and objectives
Why is finding reliable WiFi hard? (Signal bars do not show real speed; people waste time and data.) List 3-4 objectives.

## 3. Main features
Accounts, add spot with map picker, speed reports, filters, reliability score, map + JSON API, admin moderation.

## 4. Tools and technologies
Django, SQLite/PostgreSQL, Bootstrap 5, crispy-forms, Leaflet + OpenStreetMap, Chart.js, vanilla JavaScript (theme toggle, speed gauge, signal bars, map effects, confetti), WhiteNoise, Gunicorn, Git, Render, OpenCV + ffmpeg (to generate the hero background video). Mention any AI tools or tutorials used.

## 5. Development process
Day-by-day: setup, models, auth, forms, list/detail, score + map, testing + deployment. Explain the database design (Spot 1-to-many Report, User 1-to-many both).

## 6. Screenshots
One caption per screenshot.

## 7. Challenges and how you solved them
Ideas: designing the score formula (why time-weighting?), preventing spam (one report/day, validation, hide action), filtering by an average speed (database annotation), browsers cannot read other networks' signal (so data is user-reported).

## 8. Final outcome and future improvements
Working app + live link. Implemented extras: sort by distance, "report outdated" flag, speed-over-time chart. Future: favourites, email verification, report voting, time-of-day patterns.
