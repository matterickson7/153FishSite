# Continuity: 153FishSite

Last updated: 2026-12-08 (CT). Rules for every app: [infra-web docs/STANDARDS.md](https://github.com/matterickson7/infra-web/blob/main/docs/STANDARDS.md). No secrets or contact details here.

## What it does
The static company site for 153 Fish LLC: one `index.html` plus images. No build step.

## What is live
- https://www.153fishllc.com, served by Caddy on `infra-web-01` from `/var/lib/153fish/sites/www/current`.
- https://153fishllc.com redirects (301) to www.

## How it deploys
- Merge to `main`. Within about 2 minutes the infra-web deploy timer (`deploy.sh`, target `www`) exports the commit into a new release folder, switches `current`, and checks that the home page returns 200. If the check fails, it switches back.
- `CONTINUITY.md` and the git files are `export-ignore`, so they never go live.
- The Content-Security-Policy lives in infra-web `caddy/snippets.caddy` (`www_headers`), with sha256 hashes of the inline scripts and styles. If you change an inline `<script>`, `<style>` or `style=""`/`onclick` in `index.html`, update those hashes in infra-web in the same change, or the browser blocks it.

## Outside uptime check
- `.github/workflows/uptime.yml` runs every 10 minutes (public repo, so the minutes are free) and runs `.github/uptime/check.py`: www, the apex redirect, candlesandcarols `/healthz`, possetracker `/healthz`, gpa, www.gpajourney.com, and the infra-web-01 heartbeat (`/status/heartbeat.txt`, stale after 20 min). Two failed runs in a row send one alert to the Grok Bot webhook; recovery sends one more. State rides in the Actions cache.
- Secrets: `ALERT_WEBHOOK_URL`, `ALERT_WEBHOOK_SECRET`. Mute: disable the `uptime` workflow in Actions. Details: infra-web `docs/CONTINUITY.md` (Alerts).
- GitHub turns schedules off after 60 days with no commits; infra-web-01 alerts when that happens. Re-enable the workflow in Actions.
- The schedule is `3-59/10` (minutes :03, :13, ...) to stay off GitHub's busy :00 minute. infra-web-01 alerts "outside uptime check has not run in over 90 minutes" from the newest run's `created_at` in the GitHub API (re-read every 30 min, cached in `/var/lib/153fish/outside-check`). If schedules stop firing while the workflow shows active: `gh workflow disable uptime` then `gh workflow enable uptime`, then `gh workflow run uptime` (Dec 8, 2026: the new schedule never fired until re-registered).

## Rollback
- On the server: `sudo /opt/infra-web/deploy/deploy.sh rollback www` (holds the bad commit), then fix forward or `deploy.sh resume www`.
- Or revert the commit on `main`.

## Open
- Nothing. (The old DigitalOcean App Platform app for this site is gone; only `gpajourney-landing`, `gpa` and `possetracker-app` remain on App Platform.)
