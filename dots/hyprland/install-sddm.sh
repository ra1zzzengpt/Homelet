#!/usr/bin/env bash
set -Eeuo pipefail
[[ $EUID == 0 ]] || { echo 'Run as root.' >&2; exit 1; }
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
theme=/usr/share/sddm/themes/minimal-hyprland
conf=/etc/sddm.conf.d/99-minimal-hyprland.conf
if [[ -e $conf ]] && ! grep -qx '# Managed by minimal-hyprland' "$conf"; then
    echo "Refusing to overwrite $conf" >&2; exit 1
fi
if [[ -e $theme && ! -f $theme/.minimal-hyprland ]]; then
    echo "Refusing to overwrite $theme" >&2; exit 1
fi
install -d -m 755 "$theme" /etc/sddm.conf.d
backup_root=/var/lib/homelet/sddm-backups
install -d -m 700 "$backup_root"
backup=$(mktemp -d "$backup_root/$(date +%Y%m%d-%H%M%S)-XXXXXX")
if [[ -d $theme ]]; then cp -a "$theme" "$backup/theme"; fi
if [[ -e $conf ]]; then cp -a "$conf" "$backup/99-minimal-hyprland.conf"; fi
install -m 644 "$repo/config/sddm/minimal-hyprland/"{Main.qml,metadata.desktop,theme.conf,wallpaper.png,petal.png} "$theme/"
install -m 644 "$repo/config/hypr/material/"{homelet_bubble.ttf,FONT-LICENSE.txt} "$theme/"
install -m 755 "$repo/config/sddm/minimal-hyprland/Xsetup" "$theme/Xsetup"
touch "$theme/.minimal-hyprland"
printf '# Managed by minimal-hyprland\n[Theme]\nCurrent=minimal-hyprland\n[X11]\nDisplayCommand=/usr/share/sddm/themes/minimal-hyprland/Xsetup\n' > "$conf"
chmod 644 "$conf"
echo 'SDDM theme installed; it will appear at the next login screen.'
echo "Previous theme saved in $backup"
