#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
dry=false
case ${1:-} in --dry-run) dry=true;; '') ;; *) echo 'Usage: bash install.sh [--dry-run]' >&2; exit 2;; esac
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
if [[ ! -f $repo/config/hypr/hyprland.lua ]]; then
    # Before publication set this default to the actual repository clone URL.
    url=${MINIMAL_HYPRLAND_REPO:-}
    [[ -n $url ]] || { echo 'Remote bootstrap needs MINIMAL_HYPRLAND_REPO (actual Git clone URL).' >&2; exit 1; }
    dest=${MINIMAL_HYPRLAND_DEST:-$HOME/Projects/minimal-hyprland}
    if $dry; then printf 'Would clone %s into %s and run install.sh\n' "$url" "$dest"; exit; fi
    command -v git >/dev/null || { echo 'Install git first.' >&2; exit 1; }
    [[ ! -e $dest ]] || { echo "Destination already exists: $dest" >&2; exit 1; }
    mkdir -p -- "$(dirname -- "$dest")"
    git clone -- "$url" "$dest"
    exec bash "$dest/install.sh"
fi
[[ $EUID != 0 ]] || { echo 'Run as your desktop user, not root.' >&2; exit 1; }
source /etc/os-release
[[ $ID == arch || $ID == cachyos || " ${ID_LIKE:-} " == *' arch '* ]] || { echo "Unsupported OS: $ID" >&2; exit 1; }
config=${XDG_CONFIG_HOME:-$HOME/.config}
state=${XDG_STATE_HOME:-$HOME/.local/state}/minimal-hyprland
names=(hypr waybar fuzzel mako kitty)
packages=(sddm qt6-declarative qt6-svg hyprland waybar fuzzel kitty mako hyprlock hypridle grim slurp satty wl-clipboard cliphist brightnessctl wireplumber pipewire pipewire-pulse libpulse xdg-desktop-portal xdg-desktop-portal-hyprland hyprpolkitagent ttf-jetbrains-mono playerctl libnotify networkmanager bluez bluez-utils python python-gobject python-cairo gtk3 gtk-layer-shell)
# Reuse an existing icon font; only install a small symbol font when needed.
font_families=$(fc-list : family 2>/dev/null || true)
if [[ $font_families != *"Iosevka Nerd Font"* && $font_families != *"Symbols Nerd Font Mono"* ]]; then
    packages+=(ttf-nerd-fonts-symbols-mono)
fi
missing=()
for p in "${packages[@]}"; do pacman -Q "$p" >/dev/null 2>&1 || missing+=("$p"); done
printf 'Repository: %s\nOS: %s\n' "$repo" "$PRETTY_NAME"
printf 'Missing packages: %s\n' "${missing[*]:-none}"
if [[ -e $state/active ]]; then
    [[ $(cat "$state/active/repo") == "$repo" ]] || { echo 'Another checkout owns the installation.' >&2; exit 1; }
    for name in "${names[@]}"; do
        [[ -L $config/$name && $(readlink -- "$config/$name") == "$repo/config/$name" ]] || { echo "Changed destination: $config/$name; restore or uninstall first." >&2; exit 1; }
    done
fi
for name in "${names[@]}"; do printf 'Link %s -> %s\n' "$config/$name" "$repo/config/$name"; done
echo 'Install SDDM theme to /usr/share/sddm/themes/minimal-hyprland and select it in /etc/sddm.conf.d/99-minimal-hyprland.conf'
$dry && { echo 'Dry run: no files or packages changed.'; exit; }
# Fail before installing packages if user directories are inaccessible.
mkdir -p -- "$config" "$state"
[[ -w $config && -w $state ]] || { echo 'Configuration/state directories are not writable.' >&2; exit 1; }
if ((${#missing[@]})); then
    if [[ -n $(pacman -Qu) ]]; then
        echo 'Pending system upgrades detected. Complete a full upgrade yourself, then retry.' >&2; exit 1
    fi
    plan=$(pacman -Sp --print-format '%n %v' -- "${missing[@]}")
    while read -r package version; do
        installed=$(pacman -Q "$package" 2>/dev/null || true)
        [[ -z $installed || $installed == "$package $version" ]] || { echo "Dependency would change installed $package; full system maintenance required." >&2; exit 1; }
    done <<< "$plan"
    echo 'Installing missing packages using existing sync databases (no database refresh).'
    sudo pacman -S --needed -- "${missing[@]}"
fi
result=$(hyprland --verify-config -c "$repo/config/hypr/hyprland.lua" 2>&1)
printf '%s\n' "$result"
[[ $result == *'config ok'* ]] || { echo 'Hyprland validation failed.' >&2; exit 1; }
sudo bash "$repo/install-sddm.sh"
[[ ! -e $state/active ]] || { echo 'Already installed; links and original backup retained.'; exit; }
backup=$(mktemp -d "$state/backup-$(date +%Y%m%d-%H%M%S)-XXXXXX")
printf '%s\n' "$repo" > "$backup/repo"
printf '%s\n' "$config" > "$backup/config"
: > "$backup/manifest"
ln -s -- "$backup" "$state/active"
rollback() { echo 'Installation failed; restoring recorded destinations.' >&2; bash "$repo/uninstall.sh" || true; }
trap rollback ERR
for name in "${names[@]}"; do
    # Record each operation before modifying the destination.
    printf '%s\n' "$name" >> "$backup/manifest"
    if [[ -e $config/$name || -L $config/$name ]]; then mv -- "$config/$name" "$backup/$name"; fi
    ln -s -- "$repo/config/$name" "$config/$name"
done
trap - ERR
echo "Installed. Original configurations: $backup"
echo 'Configuration may reload automatically. Autostart runs at the next session start.'
echo 'To apply now after reviewing running services: hyprctl reload'
