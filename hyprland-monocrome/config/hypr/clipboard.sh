#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cache=${XDG_CACHE_HOME:-$HOME/.cache}/minimal-hyprland
runtime=${XDG_RUNTIME_DIR:?A Wayland user session is required}
db=$cache/clipboard.db
history=(cliphist -db-path "$db" -max-items 200 -min-store-length 1)
case ${1:-menu} in
    watch)
        mkdir -p -- "$cache"
        # One text watcher for this project, even after repeated startup commands.
        exec flock -n -F "$runtime/minimal-hyprland-clipboard.lock" \
            wl-paste --type text --watch "${history[@]}" store
        ;;
    menu)
        # A reload does not fire hyprland.start; ensure the watcher exists now.
        nohup bash "$0" watch >/dev/null 2>&1 </dev/null &
        if [[ ! -f $db ]]; then
            notify-send 'Clipboard history' 'No saved text yet. Copy some text first.'
            exit 0
        fi
        entries=$("${history[@]}" list)
        if [[ -z $entries ]]; then
            notify-send 'Clipboard history' 'No saved text yet.'
            exit 0
        fi
        # Keep the entry ID for decoding, but show only its preview.
        if ! selected=$(printf '%s\n' "$entries" | fuzzel --dmenu --only-match \
            --with-nth=2 --prompt='Clipboard: ' --width=60 --lines=10); then
            exit 0
        fi
        [[ -n $selected ]] || exit 0
        temporary=$(mktemp "$runtime/minimal-clipboard-XXXXXX")
        trap 'rm -f -- "$temporary"' EXIT
        # Decode first: cancelling or a failed decode must not clear the clipboard.
        printf '%s\n' "$selected" | "${history[@]}" decode > "$temporary"
        wl-copy --type 'text/plain;charset=utf-8' < "$temporary"
        ;;
    *) printf 'Usage: bash clipboard.sh [watch|menu]\n' >&2; exit 2 ;;
esac
