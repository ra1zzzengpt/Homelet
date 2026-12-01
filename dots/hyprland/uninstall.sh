#!/usr/bin/env bash
set -Eeuo pipefail
state=${XDG_STATE_HOME:-$HOME/.local/state}/minimal-hyprland
[[ -L $state/active ]] || { echo 'No active installation.'; exit; }
backup=$(readlink -- "$state/active")
repo=$(cat "$backup/repo")
config=$(cat "$backup/config")
mapfile -t names < "$backup/manifest"
# Refuse to overwrite anything the user replaced after installation.
for name in "${names[@]}"; do
    case $name in hypr|waybar|fuzzel|mako|kitty) ;; *) echo 'Invalid manifest.' >&2; exit 1;; esac
    if [[ -e $config/$name || -L $config/$name ]]; then
        [[ -L $config/$name && $(readlink -- "$config/$name") == "$repo/config/$name" ]] || { echo "Preserving changed destination: $config/$name. Move it aside before retrying." >&2; exit 1; }
    fi
done
for name in "${names[@]}"; do
    if [[ -L $config/$name ]]; then rm -- "$config/$name"; fi
    if [[ -e $backup/$name || -L $backup/$name ]]; then cp -a -- "$backup/$name" "$config/$name"; fi
    echo "Restored $config/$name"
done
rm -- "$state/active"
echo "Backup retained at $backup. Packages retained. Reload Hyprland when ready."
