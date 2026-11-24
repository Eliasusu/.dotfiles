#!/usr/bin/env bash
# Enlaza en un worktree nuevo los archivos locales (ignorados por git) del clone principal.
# Uso: enlazar.sh [<repo_root> <checkout_path>]   (sin args, lee HERDR_PLUGIN_EVENT_JSON)
set -euo pipefail

ARCHIVOS=(CLAUDE.local.md vault)

if [[ $# -eq 2 ]]; then
  repo="$1"; wt="$2"
else
  repo="$(jq -r '.data.workspace.worktree.repo_root // empty' <<<"${HERDR_PLUGIN_EVENT_JSON:-}")"
  wt="$(jq -r '.data.worktree.path // empty' <<<"${HERDR_PLUGIN_EVENT_JSON:-}")"
fi
[[ -n "$repo" && -n "$wt" && -e "$wt/.git" && "$repo" != "$wt" ]] || exit 0

for f in "${ARCHIVOS[@]}"; do
  [[ -e "$repo/$f" && ! -e "$wt/$f" && ! -L "$wt/$f" ]] || continue
  ln -s "$repo/$f" "$wt/$f"
  echo "enlazado $wt/$f -> $repo/$f"
done
