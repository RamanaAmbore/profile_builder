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

The RamboQuant portfolio entry currently has 4 `images` entries labeled Pulse, Derivatives,
Orders, Charts — **all 4 still point at the same placeholder file
(`rambo_quant_dashboard.png`)** pending real screenshots of those four ramboq pages. Replace
the `file:` values once real screenshots exist; no template change needed, it's a pure YAML
edit.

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

Push to `main` → GitHub webhook → `adnanh/webhook` listener (port 9000 on the server,
shared with at least one other small site via the same `hooks.json`) → fires
`deploy/deploy.sh` → `git fetch && git reset --hard origin/main`, installs deps into the
FastAPI venv, restarts `streamlit_profile_builder.service`. The script also self-syncs
`deploy/hooks.json` → `/opt/webhook/hooks.json` and restarts the webhook service last (it's
its own parent process, so this must be the final step).

Server layout mirrors ramboq's: `/opt/streamlit_profile_builder` sits alongside
`/opt/ramboq` / `/opt/ramboq_dev` under the same `/opt/` parent. This is a **separate**
webhook listener instance from ramboq's own (`ramboq_hook.service`, port 9001) — no shared
state, no port conflict, but also no shared hardening: unlike ramboq's hook, this one's
GitHub webhook has **no HMAC secret / signature verification** on the trigger rule (it
matches on `ref == refs/heads/main` only). A worthwhile future hardening pass, not yet done
— low real-world risk since the deploy script only ever pulls from the real authenticated
GitHub repo, so a forged trigger can at most cause a disruptive restart, not inject code.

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
