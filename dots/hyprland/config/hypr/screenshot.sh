#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
case ${1:-region} in
    region) area=$(slurp) || exit 0; [[ -n $area ]] || exit 0 ;;
    full) area= ;;
    *) echo 'Usage: bash screenshot.sh [region|full]' >&2; exit 2 ;;
esac
image=$(mktemp --suffix=.png "${XDG_RUNTIME_DIR:-/tmp}/minimal-shot-XXXXXX")
trap 'rm -f -- "$image"' EXIT
if [[ -n $area ]]; then grim -g "$area" "$image"; else grim "$image"; fi
pictures=$(xdg-user-dir PICTURES 2>/dev/null || true)
output_dir=${pictures:-$HOME/Pictures}/Screenshots
mkdir -p -- "$output_dir"
output=$output_dir/Screenshot-$(date +%Y%m%d-%H%M%S-%N).png
[[ ! -e $output ]] || { echo 'Screenshot filename already exists.' >&2; exit 1; }
# Enter copies the edited PNG; Save writes it to Pictures/Screenshots; Esc cancels.
satty --filename "$image" --output-filename "$output" \
    --copy-command 'wl-copy --type image/png' --initial-tool arrow \
    --actions-on-enter save-to-clipboard --actions-on-escape exit \
    --early-exit all --corner-roundness 0 --font-family 'JetBrains Mono'
