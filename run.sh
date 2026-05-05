#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Compile Blueprint UI templates: data/ui/*.blp -> data/ui/*.ui
for blp in "$HERE"/data/ui/*.blp; do
    blueprint-compiler compile "$blp" > "${blp%.blp}.ui"
done

export PYTHONPATH="$HERE/src${PYTHONPATH:+:$PYTHONPATH}"
glib-compile-schemas "$HERE/data"
export GSETTINGS_SCHEMA_DIR="$HERE/data${GSETTINGS_SCHEMA_DIR:+:$GSETTINGS_SCHEMA_DIR}"
exec python3 -m tonic "$@"
