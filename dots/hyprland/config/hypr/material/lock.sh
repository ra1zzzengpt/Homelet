#!/usr/bin/env bash
# Real session locking and PAM remain inside Hyprlock. Never delay locking for an overlay.
custom=$HOME/.local/lib/homelet/hyprlock
if [[ -x $custom ]]; then
    "$custom" "$@"
    result=$?
    [[ $result == 0 ]] && exit 0
fi
exec /usr/bin/hyprlock "$@"
