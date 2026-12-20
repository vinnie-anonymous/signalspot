# Restyle: SignalSpot look and JavaScript behaviour

**Files:** `static/css/style.css`, `static/js/main.js`, `templates/base.html`, `home.html`, `spots/_card.html`, `spot_detail.html`, `map.html`, `spot_list.html`

## Design
- Palette: navy, turquoise and orange, sampled from the logo (see `docs/BRANDING.md`). Change it in one place: the `:root` variables at the top of `style.css`.
- Fonts: Space Grotesk (headings) and Inter (body) from Google Fonts, with system-font fallbacks.
- Custom SVG logo in the navbar and an emoji favicon.
- Bootstrap's blue is replaced by overriding its CSS variables (`--bs-primary`, button variables, etc.), so the same Bootstrap classes now use the new brand.

## JavaScript features (`static/js/main.js`, plain JS, no extra libraries)
1. **Dark / light theme toggle**: uses Bootstrap 5.3's `data-bs-theme`. The choice is saved in `localStorage`; a small inline script in `<head>` applies it before the page paints, so there is no flash. Map tiles and the chart adapt to the theme too.
2. **Animated score rings**: a CSS `conic-gradient` ring whose `--p` value is animated from 0 to the spot's score when the card scrolls into view.
3. **Count-up statistics** on the home page.
4. **Scroll-reveal** for cards (IntersectionObserver with a small stagger).
5. **Rotating hero word** (cafes, libraries, campuses ...).
6. **Navbar shadow** after scrolling; active page highlighted.
7. **Auto-dismissing flash messages** (6 seconds).
8. **Auto-applying filters** on the Browse page when a dropdown, checkbox or field changes.
9. Respects `prefers-reduced-motion`: animations are skipped for users who ask for that. Without JavaScript the page still works and shows all content.

## Test it
Toggle the moon/sun button; refresh (theme should stick). Scroll the home page and watch the cards and numbers animate. On Browse, change the "Type" dropdown and the list updates by itself.
