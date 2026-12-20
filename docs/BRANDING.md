# Branding: colours, logo and wording

Current look: **navy + turquoise + orange**, sampled directly from your logo, with professional wording. The logo symbol is in the navbar badge and the full logo is on the log-in and sign-up pages.

## Colours (one place: `static/css/style.css`, the `:root` block at the top)
| Variable | Meaning | Now |
|---|---|---|
| `--brand` | main colour (primary buttons, active items) | `#1b2e4e` navy |
| `--brand-dark` | hover / pressed state | `#16253f` |
| `--brand-glow` | turquoise highlights, verified badge, dark-mode buttons and links | `#08cfc2` |
| `--accent` / `--accent-light` | orange (second half of the name, active menu line, hero numbers, stars) | `#fd5e3c` / `#fd7b5f` |
| `--ink` | the deep navy of the navbar and hero | `#0c1625` |
Light-mode links use a darker turquoise (`#048078`) because the bright turquoise is hard to read on white.
In dark mode the primary colour switches to turquoise, because navy buttons would disappear on a navy page.
The Bootstrap overrides below the variables (`--bs-primary`, `--bs-primary-rgb`, link and button colours) must be changed together with the variables above.
The score colours (green, blue, amber, red) are meaning-based and are left alone on purpose.
The background video uses the same palette: edit the colours at the top of `tools/make_hero_video.py` and run it again.

## Wording (one place: `BRANDING` in `config/settings.py`)
`name`, `name_first` / `name_second` (the two-tone name in the navbar), `tagline`, `description`, `hero_title`, `hero_words` (the rotating words, comma separated), `hero_lead` and `footer`. Page text such as button labels lives in the templates in `templates/`.

## Logo
Your original file is processed by `tools/prepare_logo.py`:
```bash
pip install -r tools/requirements.txt
python tools/prepare_logo.py path/to/your_logo.png
```
It writes `logo-icon.png` (symbol, navbar), `logo-full.png` (symbol + name), `favicon.png`, `favicon.ico` and `apple-touch-icon.png` to `static/img/`. The logo is shown on a white tile, so it stays readable in dark mode and on the dark navbar.
