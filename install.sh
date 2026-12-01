#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
if ! command -v python3 >/dev/null; then
    echo 'Homelet requires Python 3. Install it on Arch with: sudo pacman -Syu --needed python'
    exit 1
fi
exec python3 "$root/homelet.py" "$@"
