#!/usr/bin/env bash
# Install Fairmind Antigravity plugins globally (~/.gemini/config/plugins/)
# or into a workspace (<repo>/.agents/plugins/).
#
# Usage:
#   ./install.sh                              # install all plugins globally
#   ./install.sh fairmind-coding              # install one plugin globally
#   ./install.sh --workspace /path/to/repo    # install all plugins in a workspace
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC_PLUGINS="$SCRIPT_DIR/plugins"
DEST_ROOT="${HOME}/.gemini/config/plugins"
SELECTED=()

while [ $# -gt 0 ]; do
  case "$1" in
    --workspace)
      DEST_ROOT="${2:?--workspace needs a directory}/.agents/plugins"
      shift 2
      ;;
    -h|--help)
      sed -n '2,9p' "$0"
      exit 0
      ;;
    *)
      SELECTED+=("$1")
      shift
      ;;
  esac
done

if [ "${#SELECTED[@]}" -eq 0 ]; then
  for d in "$SRC_PLUGINS"/*/; do
    [ -f "$d/plugin.json" ] && SELECTED+=("$(basename "$d")")
  done
fi

mkdir -p "$DEST_ROOT"

for name in "${SELECTED[@]}"; do
  src="$SRC_PLUGINS/$name"
  if [ ! -f "$src/plugin.json" ]; then
    echo "Unknown plugin: $name" >&2
    exit 1
  fi
  dest="$DEST_ROOT/$name"
  rm -rf "$dest"
  cp -R "$src" "$dest"
  # Resolve portable <PLUGIN_ROOT> placeholders to the concrete install path
  python3 - "$dest" <<'PY'
import sys
from pathlib import Path

dest = Path(sys.argv[1]).resolve()
dest_str = str(dest)
targets = (
    list((dest / "skills").glob("*/SKILL.md"))
    + list((dest / "agents").glob("*.md"))
    + ([dest / "rules" / "AGENTS.md"] if (dest / "rules" / "AGENTS.md").is_file() else [])
)
for path in targets:
    text = path.read_text(encoding="utf-8")
    updated = text.replace("<PLUGIN_ROOT>", dest_str)
    if updated != text:
        path.write_text(updated, encoding="utf-8")
PY
  echo "Installed $name -> $dest"
done

echo "Done. Enable or inspect the plugins under Customizations -> Plugins in Antigravity."
