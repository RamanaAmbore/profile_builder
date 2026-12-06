#!/usr/bin/env bash
#
# deploy.sh — pull latest code, install dependencies, restart the portfolio site.
#
# Lives at /opt/webhook/deploy.sh on the server and is triggered by the
# adnanh/webhook listener (hook id "deploy") on every push to main.
#
# The systemd unit is still named `streamlit_profile_builder.service` for
# historical continuity with the /opt/streamlit_profile_builder folder —
# the app it runs is a FastAPI/uvicorn process on port 8002.

set -euo pipefail

REPO_DIR="/opt/streamlit_profile_builder"
VENV_DIR="$REPO_DIR/fastapi_site/.venv"
REQS="$REPO_DIR/fastapi_site/requirements.txt"
SERVICE="streamlit_profile_builder.service"
WEBHOOK_SERVICE="webhook.service"
BRANCH="main"

log() { echo "[$(date -u +%FT%TZ)] $*"; }

cd "$REPO_DIR"

log "Fetching $BRANCH"
git fetch --quiet origin "$BRANCH"
git reset --hard "origin/$BRANCH"

if [[ ! -d "$VENV_DIR" ]]; then
    log "Creating FastAPI virtualenv at $VENV_DIR"
    python3 -m venv "$VENV_DIR"
fi

log "Installing dependencies"
"$VENV_DIR/bin/pip" install --quiet --no-cache-dir --upgrade pip
"$VENV_DIR/bin/pip" install --quiet --no-cache-dir -r "$REQS"

log "Restarting $SERVICE"
sudo /bin/systemctl restart "$SERVICE"

# Sync webhook hook definitions — MERGE by "id", never blind-overwrite.
# /opt/webhook/hooks.json is a SHARED file: other projects (e.g.
# marathakalyanam) have their own hook entries added directly on the
# server, outside this repo. This repo's deploy/hooks.json only ever
# contains the entries THIS project owns ("deploy"); a blind `cp` would
# silently delete every other project's hook entry on the next deploy
# (this happened once — see CLAUDE.md). The merge below replaces/inserts
# only the ids this repo's own hooks.json defines and leaves every other
# id on the live file untouched. Restart webhook last — it is the parent
# process of this script, so restarting it kills this process; all work
# above is already complete by this point. On any merge failure, the live
# file is left untouched (never partially written) and restart is skipped.
HOOKS_SRC="$REPO_DIR/deploy/hooks.json"
HOOKS_DST="/opt/webhook/hooks.json"
if [[ -f "$HOOKS_SRC" ]]; then
    MERGED_TMP="$(mktemp)"
    if python3 - "$HOOKS_SRC" "$HOOKS_DST" "$MERGED_TMP" <<'PYEOF'
import json, sys
src_path, dst_path, tmp_path = sys.argv[1:4]
with open(src_path) as f:
    own_hooks = json.load(f)
if not isinstance(own_hooks, list):
    raise SystemExit("deploy/hooks.json must be a JSON list")
own_ids = {h["id"] for h in own_hooks}
try:
    with open(dst_path) as f:
        live_hooks = json.load(f)
    if not isinstance(live_hooks, list):
        live_hooks = []
except (FileNotFoundError, json.JSONDecodeError):
    live_hooks = []
merged = [h for h in live_hooks if h.get("id") not in own_ids] + own_hooks
with open(tmp_path, "w") as f:
    json.dump(merged, f, indent=2)
    f.write("\n")
PYEOF
    then
        if ! diff -q "$MERGED_TMP" "$HOOKS_DST" &>/dev/null; then
            log "Updating hooks.json (merged by id) and restarting $WEBHOOK_SERVICE"
            mv "$MERGED_TMP" "$HOOKS_DST"
            sudo /bin/systemctl restart "$WEBHOOK_SERVICE"
        else
            log "hooks.json merge produced no change — skipping restart"
            rm -f "$MERGED_TMP"
        fi
    else
        log "ERROR: hooks.json merge failed — leaving $HOOKS_DST untouched"
        rm -f "$MERGED_TMP"
    fi
fi

log "Deploy complete: $(git rev-parse --short HEAD)"
