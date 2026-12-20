# Daily Layer

Shop site for daily 3D-printable models. Static site served by Cloudflare Pages (no build step).

- `index.html` — the shop
- `catalog.json`, `journal.json` — data the page reads
- `products/<slug>/` — cover render, web preview meshes, free download zips
- `agent/` — generator code the daily agent uses (paid files are delivered by the checkout provider, not hosted here)

## Deploy note
Cloudflare Workers Builds redeploys the whole `public/` folder on every push to `main`, so one successful build publishes every earlier drop too.
The build has failed intermittently since mid-November (for example 2026-12-06, 12-07, 12-08, 12-13, 12-19 and 12-20 failed while 12-05 and 12-12 succeeded; every build since 12-13 has failed, so the cause is likely on the Cloudflare side and needs a look at the build log in the dashboard); the logs are only in the Cloudflare dashboard. When the check run "Workers Builds: dailylayer" reports failure, the daily run pushes once more.
