# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this is

Ramana Ambore's personal portfolio site, live at **https://ramanaambore.me**. FastAPI +
Jinja2 + Plotly + Alpine.js + Tailwind (CDN). Despite the repo/folder name
(`streamlit_profile_builder`), there is no Streamlit here — the app is a plain FastAPI/
uvicorn service under `fastapi_site/`.

Full architecture, feature list, and local run instructions: [README.md](README.md).
Deployment config reference (nginx, systemd, webhook): [deploy/README.md](deploy/README.md).

## Single source of truth

**[setup/yaml/profile_data.yaml](setup/yaml/profile_data.yaml)** drives everything — the
page, the Plotly charts (`fastapi_site/charts.py`), the generated PDF and plain-text resume
(`fastapi_site/resume_builder.py`), and SEO/JSON-LD metadata. `main.py` does
`yaml.safe_load()` and passes the whole dict straight into Jinja as `d`. Edit the YAML, not
hardcoded template content. Sections: `education`, `certifications`, `technical skills`,
`social`, `portfolio`, `projects` (the client/employment timeline), `interests`.

Images referenced from YAML live in `setup/images/`, served at `/images/<file>`.

## Keep this in sync with ramboq and the public profile

This site is Ramana's professional front door. Whenever ramboq (the live trading platform
at ramboq.com) gains a real new capability, or a certification/credential changes, reflect
it here too — and in the GitHub profile README — so all three stay consistent:
- **Certifications** (`certifications:` in the YAML) — currently FRM, CCAP (Claude Certified
  Architect – Professional), CFA (L1/L2), DB2 DBA, Six Sigma, PMP, Java.
- **Portfolio entry** for RamboQuant (`portfolio:` → `RamboQuant Analytics...`) — its
  `summary`/`technology`/`github` fields should track ramboq's actual current architecture
  (multi-broker, agent automation, HALT kill-switch, etc.), not a stale snapshot. The GitHub
  link is the real repo: `github.com/RamanaAmbore/ramboquant-algo-trader` (NOT `/ramboq` —
  that was a stale URL from before the repo was renamed; double-check this hasn't drifted
  again before trusting it).
- Do not overclaim: the RamboQuant summary deliberately frames it as a FinTech SaaS platform
  built for RamboQuant Analytics LLP, "not a personal trading system" — keep that framing
  unless Ramana says otherwise.

## Portfolio screenshot gallery + lightbox (added 2026-12-06)

A portfolio entry can carry either:
- `images: [{file: ..., label: ...}, ...]` — renders as a 2×2 click-to-enlarge gallery
  (`fastapi_site/templates/index.html`, portfolio section). Clicking a tile dispatches
  `lightbox-open` (Alpine `$dispatch`) to the global lightbox component (near the end of
  `index.html`, right after the Card Info Panel). Tile buttons use `@click.stop` so the
  click doesn't also bubble into the parent `<article>`'s own `card-lock` dispatch.
- `image: <file>` (singular) — the old single-image fallback, still supported for any entry
  without a gallery.

The RamboQuant portfolio entry uses the real 4-screenshot gallery (2026-12-06): operator-
supplied DEMO-mode captures of Pulse, Derivatives, Automation, and Charts
(`rambo_pulse.jpg`, `rambo_derivatives.jpg`, `rambo_automation.jpg`, `rambo_charts.jpg` in
`setup/images/`), resized to 1600px wide and re-encoded as JPEG (sips, quality 82) to keep
each file under ~500KB — the raw screenshots were 1.2-2.9MB PNGs. All four show the DEMO
badge and only masked account codes (`ZG####`/`ZJ####`, this platform's own
`mask_account()` convention) — never real/unmasked account identifiers. Real positions,
P&L figures, and account codes must never appear in a public screenshot; any future
replacement must keep the same DEMO-mode-only, masked-accounts-only standard.

## Alpine.js conventions

Global, event-driven overlay components (not per-card local state) live near the end of
`index.html`, outside `<main>` (to avoid `overflow-x-hidden` / stacking-context issues with
`position: fixed`). Two exist:
- **Card Info Panel** — hover-peek / click-lock info card for cert/education/portfolio
  cards. Listens for `card-peek` / `card-lock` / `card-out` on `window`.
- **Screenshot Lightbox** — full-screen image viewer. Listens for `lightbox-open` on
  `window`, closes on Escape, backdrop click, or its own close button.

Follow this pattern (global component + `$dispatch` from any trigger element) for any new
overlay rather than adding local per-component modal state.

## Deployment

Push to `main` → GitHub webhook POSTs to `https://ramanaambore.me/hooks/deploy` (nginx
proxies `/hooks/` to the local `adnanh/webhook` listener on port 9000 — GitHub never talks
to port 9000 directly; the firewall only allows 22/80/443) → fires `deploy/deploy.sh` →
`git fetch && git reset --hard origin/main`, installs deps into the FastAPI venv, restarts
`streamlit_profile_builder.service`. **`/opt/webhook/deploy.sh` is a separate file outside
this repo's own checkout and does NOT auto-sync from `deploy/deploy.sh`** — a change to the
script needs a manual `scp`/copy to the server in addition to pushing.

Server layout mirrors ramboq's: `/opt/streamlit_profile_builder` sits alongside
`/opt/ramboq` / `/opt/ramboq_dev` under the same `/opt/` parent. This is a **separate**
webhook listener instance from ramboq's own (`ramboq_hook.service`, port 9001) — no shared
state, no port conflict.

**`/opt/webhook/hooks.json` is shared with at least one other, unrelated project**
(deployed from a different repo entirely) that added its own hook entry directly on the
server, never through this repo. `deploy/hooks.json` in THIS repo only ever lists the one
hook id this project owns (`deploy`) — never add another project's hook definition here.
The deploy script merges by `id` (replaces/inserts only the ids this repo defines, leaves
every other id on the live file untouched) specifically because an earlier version did a
blind `cp` and silently deleted the other project's hook entry the first time this pipeline
ran after a long quiet period. If you ever touch the hooks-sync block in `deploy/deploy.sh`,
re-verify `cat /opt/webhook/hooks.json` on the server still lists every hook id it should
after your next deploy, not just this project's own.

**If `.git` ownership ever regresses to a permission error on push** (`insufficient
permission for adding an object to repository database .git/objects` in
`journalctl -u webhook.service`), it's because `webhook.service` runs as `www-data` but
some `.git/objects` entries got created by `root` (e.g. an SSH session running `git`
commands directly as root). Fix: `sudo chown -R www-data:www-data /opt/streamlit_profile_builder`.

There is no single prod/dev split here — `main` is the only branch and it IS production.
Before pushing anything non-trivial, consider testing locally first:
```bash
cd fastapi_site && source .venv/bin/activate && uvicorn main:app --host 127.0.0.1 --port 8899
```

## Memory

This project has its own small memory file at [memory/MEMORY.md](memory/MEMORY.md) /
[memory/project_checkpoint.md](memory/project_checkpoint.md) — a known-good commit to revert
to if a CSS/perf change goes wrong. This is separate from and does not replace Claude Code's
own global memory system.
