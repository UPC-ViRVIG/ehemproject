# EHEM — Static Archive

Static version of the EHEM project website, restored from a WordPress backup.

**Website:** https://upc-virvig.github.io/ehemproject/

The archive preserves the original content, news, images, galleries, video, interactive map, and responsive design. Fonts and media are hosted locally. Links to 3D viewers, publications, team profiles, and social media are external.

A project closure notice appears on the homepage and in Newsroom. The contact form, search, analytics, and cookie consent tools have been removed.

## Deployment

1. Push the project files to the `main` branch of `UPC-ViRVIG/ehemproject`, respecting `.gitignore`.
2. In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**.
3. The included workflow builds `_site/` and deploys it automatically.

Do not upload `_site/` or `.work/`. Deployment does not require WordPress, PHP, MySQL, or Node packages.

The redirect from `ehemproject.eu` must be configured separately with the domain or hosting provider.

## Maintenance

Edit the HTML and public assets directly. Archive-specific adjustments are in `assets/archive.css` and `assets/archive.js`.

- `scripts/check-static.py` validates local links, resources, and deployment files.
- `scripts/check-browser.cjs` tests responsive layouts and interactions. Requires Playwright and Chromium.
- `scripts/export-static.py` documents the original conversion. It requires the temporary source files in `.work/` and is not needed for deployment.
