# Minimal Hyprland

A small, monochrome Wayland desktop: black background, square opaque windows,
one-pixel borders, two-pixel spacing, no wallpaper, blur or shadows.
Configuration uses the official Hyprland Lua API, checked with Hyprland 0.56.2.

## Components and requirements

Arch Linux or an Arch derivative with pacman, Bash, Git and a working Hyprland
session. Components: Waybar, Fuzzel, Kitty, Mako, Hyprlock, Hypridle, Grim, Slurp,
wl-clipboard, brightnessctl, PipeWire/WirePlumber, playerctl, libnotify and
JetBrains Mono. Clicking WIFI or BT opens a small monochrome Fuzzel menu at the
upper right, using nmcli and bluetoothctl. No GNOME settings window or extra
applet runs in the background. NetworkManager, BlueZ, portals and the existing
power manager remain system responsibilities. Hyprpolkitagent supplies prompts.
Wi-Fi supports saved profiles and personal/open networks; passwords go through
masked input and stdin. New enterprise/hidden networks need a profile configured
separately. Bluetooth supports scanning, connect/disconnect and pairing devices
that do not require PIN entry or numeric confirmation. For those pairing flows,
use an interactive `bluetoothctl` agent once; subsequent connections use the menu.
Esc closes a menu without changing a connection. Scans run only on request.
Browser/file manager bindings use the existing Zen Browser and Nautilus; edit
these commands if installing on another computer.

## Installation

From this checkout:

```sh
bash install.sh --dry-run
bash install.sh
```

The installer requests sudo for missing packages and for installing the SDDM theme. It selects the minimal black and white theme without changing the display server or enabling a display manager. Existing SDDM settings remain in place; remove `/etc/sddm.conf.d/99-minimal-hyprland.conf` to restore the previous theme. The theme files are installed under `/usr/share/sddm/themes/minimal-hyprland`.

For packages, it uses existing pacman
sync databases without refreshing them. It refuses known pending upgrades or a
transaction that changes an installed dependency. If databases/packages are
outdated or incompatible, perform normal full system maintenance yourself and
retry; the installer never performs a system upgrade or `pacman -Sy`.

Whole existing `hypr`, `waybar`, `fuzzel`, `mako` and `kitty` configuration
paths are moved into a unique timestamped backup under
`${XDG_STATE_HOME:-~/.local/state}/minimal-hyprland/`. Their replacements are
symlinks into this checkout. Keep the checkout in place. Reinstallation retains
the original backup. Installation failures attempt rollback; backups remain
available for manual recovery. Do not edit the installation manifest.

Hyprland can automatically reload when its configuration changes. Autostart
runs on a session start, not on reload. To apply in an existing session, first
review running desktop processes, then reload with `hyprctl reload` and start
Waybar, Mako and Hypridle once. Stop the previous shell/notification/idle
components before starting their replacements. This repository does not kill
processes or terminate the session automatically.

### Future remote installation

There is no published repository URL yet. After publishing, set the `url`
default in `install.sh` to the real Git clone URL. Then the requested
`bash <(curl -fsSL "$INSTALL_URL")` form will clone the checkout into
`~/Projects/minimal-hyprland` before running its installer. Until that default
is configured, export `MINIMAL_HYPRLAND_REPO` with the real clone URL.
`MINIMAL_HYPRLAND_DEST` can override the permanent destination.

To inspect before executing, set `INSTALL_URL` to the actual raw installer URL:

```sh
curl -fsSL "$INSTALL_URL" -o /tmp/minimal-hyprland-install.sh
less /tmp/minimal-hyprland-install.sh
bash /tmp/minimal-hyprland-install.sh --dry-run
bash /tmp/minimal-hyprland-install.sh
```

## Removal and recovery

```sh
bash uninstall.sh
```

Only symlinks owned by this installation are removed. Original configurations
are copied back, and backups and packages are retained. If you replaced a
managed link with your own files, move that replacement aside first; uninstall
refuses to overwrite it. Reload Hyprland after restoration. Stop newly started
components and restart your previous desktop components as appropriate.

## Keys

| Binding | Action |
| --- | --- |
| Super+T / D | Kitty / Fuzzel |
| Super+C | Text clipboard history |
| Super+F / E | Existing browser / file manager |
| Super+Q | Close window |
| Super+arrows | Focus |
| Super+Ctrl+arrows | Move window |
| Super+Shift+arrows | Resize window |
| Super+Ctrl+F / Super+Shift+F | Fullscreen / floating |
| Super+1…0 / Super+Shift+1…0 | Workspace / move window to workspace |
| Super+left/right mouse drag | Move / resize |
| Super+Space | Switch US/Russian keyboard layout |
| Super+L / power key | Lock |
| Super+R | Reload configuration |
| Print / Super+Print | Region / all displays to clipboard |
| Shift+Print / Super+Shift+Print | Region / all displays in Satty editor |
| Audio, microphone, brightness and media keys | Native controls |

Three-finger horizontal swipes switch workspaces. The former Super+Space media
binding conflicted with layout switching and is omitted. Serpantinum widgets,
wallpaper shortcuts are omitted.

## Editing and displays

`config/hypr/hyprland.lua` contains startup and monitor defaults;
`config/hypr/config/` contains settings and bindings. Other component folders
hold their normal native configuration files. Edit these files directly.

`config/hypr/host.lua` is ignored by Git and holds local monitor overrides. The
prepared laptop profile is `eDP-1`, 2880×1920 at 120 Hz, scale 1.6. Other displays
use their preferred mode, automatic placement and scale 1. A fresh clone works
without a host file. Use `hyprctl monitors` to determine names and modes, then
add explicit `hl.monitor` calls to the local file. No NVIDIA overrides exist.
The panel height is 23 logical pixels and follows compositor scaling.

Validate changes with:

```sh
hyprland --verify-config -c "$PWD/config/hypr/hyprland.lua"
hyprctl configerrors
```

## Laptop behavior

Touchpad tapping and natural scrolling are enabled; two-finger scrolling uses
libinput's default. Brightness is bounded above zero. Waybar reads CPU/RAM every
10 seconds and battery every 60 seconds; battery transitions at 20% and 10%
produce notifications without another daemon.

Hypridle locks after five minutes and before system sleep. It does not schedule
suspend or handle the lid; systemd-logind and the existing power manager keep
those policies. Avoid running a second idle/lock manager. The old configuration
started Serpantinum, clipboard history watchers and Easyeffects; the new one
does not. Existing services are not disabled by the installer.

After installation, manually check brightness, audio, tap/scroll/swipe, lock and
unlock, Wi-Fi/Bluetooth, battery notifications and external displays. Check lid
sleep and resume only when you are ready to suspend the laptop.

## Validation in the preparation environment

The Lua parser, shell syntax and an isolated installation/reinstallation/restore
exercise passed. The latter used a mocked package inventory and real file
operations. Live installation was attempted but blocked by the environment's
read-only home-directory policy before config replacement. Fuzzel, Mako,
Hyprlock and Hypridle are still missing; their runtime configuration, session
services and suspend/resume remain unverified. No active session was reloaded.

### Weather

Waybar shows Saint Petersburg temperature using [Open-Meteo](https://open-meteo.com/).
Hover for apparent temperature, wind and the data timestamp. One small Python
script runs every 30 minutes with a 10-second request timeout, without an API key
or additional daemon. Offline/unavailable data is shown as `--°C`. Coordinates
are sent to Open-Meteo. Edit `config/waybar/weather.json` to change the city.
This host-specific file is ignored by Git; fresh clones show `--°C` until it
is created with `city`, `latitude` and `longitude` fields.

### Panel popups

The center reads `Date | Time | Weather`. Click the date for a month calendar.
Click `VOL` for a compact 0–100% volume slider; right-click still toggles mute.
`PWR` opens lock/reboot/power-off buttons, with confirmation for the last two.
`GH` shows the public contribution calendar for the username in the ignored
`config/waybar/github.json` file (`{"username": "your-login"}`). The prepared local
profile uses ra1zzzengpt. White/grey squares show GitHub's contribution levels.

All popups share one small GTK3 / gtk-layer-shell application using already
installed libraries. Close with Esc, ×, or the same panel button. No popup process
stays running after its window closes. Failures are shown inside the window.

GitHub data is requested directly from the public GitHub contribution page only
when opened and cached for six hours under `~/.cache/minimal-hyprland`. No token
or third-party API is used. An old cache can be shown offline. This HTML endpoint
is not a stable API; a layout change will show an error instead of inventing data.
New clones need the local username file before the GitHub popup can load.

The preparation sandbox cannot access the live Wayland/session bus. Imports,
CSS, click configuration and mocked cache handling are checked locally; actual
mouse interaction and the live GitHub response still require a session check.

Panel menus, popup labels, calendar names and notifications use English. The
system tray is intentionally omitted; WIFI, BT, VOL and PWR provide direct controls.

Small monochrome Nerd Font symbols identify the right-hand indicators; hover
for English labels. Numbers remain JetBrains Mono. The local Iosevka Nerd Font
is reused; on other machines the installer adds Symbols Nerd Font Mono only
when neither supported icon font is present. Icons add no background processes.

### Fast animation trial

Window opening uses a subtle 98–100% size transition; workspace switching uses
a short 10% slide. Other animation branches stay disabled. Set `fastAnimations`
to `false` at the top of `config/hypr/config/settings.lua` to disable the trial.

### Timer, stopwatch and notifications

Click the date for the calendar, or the time for Timer / Stopwatch tabs. Set
minutes/seconds and Start a timer; Cancel / reset cancels it. The stopwatch
supports Start, Pause and Reset. Both retain their state when the popup closes.
The display updates once per second only while open. No Python process stays
running for the clock when its popup is closed.

Timer delivery uses a transient user systemd timer and notify-send. At expiry,
a small monochrome Mako notification appears at the top right for 10 seconds.
Timers count real elapsed time and do not wake the laptop; a deadline passed
during sleep is delivered after resume. Stopwatch elapsed time includes sleep.
Clock state is session-local in `$XDG_RUNTIME_DIR/minimal-hyprland`; restarting
the laptop clears it. General notifications use the same corner and last five
seconds by default. Reload changes with `makoctl reload` and restart Waybar.

### Clipboard history

Super+C opens a searchable Fuzzel menu of the last 200 copied text entries.
Select an entry to copy it back, then paste normally with Ctrl+V (or the
application's paste shortcut). Esc leaves the clipboard unchanged.
Cliphist and wl-paste capture text only; images are not stored. A single watcher
starts with Hyprland. For an existing session, start it once with:

```sh
nohup bash ~/.config/hypr/clipboard.sh watch >/tmp/minimal-clipboard.log 2>&1 &
```

History starts when this watcher starts. It is kept in
`${XDG_CACHE_HOME:-~/.cache}/minimal-hyprland/clipboard.db`, outside Git; old
cliphist databases remain untouched. Cliphist skips clipboard content marked
sensitive by supporting applications; ordinary copied text is retained locally.

### Screenshots and workspace buttons

Shift+Print selects a region and opens Satty for cropping, arrows, text and other
annotations. Super+Shift+Print edits a capture of all outputs. Enter copies the
edited image; Save writes to your Pictures/Screenshots folder; Esc exits without
saving. Plain Print and Super+Print still copy screenshots directly. Satty runs
only while editing. Temporary captures are removed when it exits.

Workspace buttons 1–9 are always visible. Empty workspaces are grey, occupied
ones light grey, and the active one white with an underline. Clicking a number
uses the Lua focus dispatcher. Super+0 still accesses workspace 10 via keyboard.
Waybar 0.15's built-in workspace buttons send legacy commands, so this configuration
uses nine custom buttons updated by a small event listener on the Hyprland IPC
socket. Status files live in XDG_RUNTIME_DIR; there is no periodic polling.

### SSH availability

Click `SSH` to check the server in `config/waybar/ssh.json` (ignored by Git):
`{"host": "example.org", "port": 2222}`. The popup opens one TCP connection,
shows connection time and checks for an SSH identification banner. It does not
log in. `Check again` repeats the check; there is no background polling. TCP
connect time is not ICMP ping, and a banner does not guarantee authentication
or server health. A timeout can mean a firewall or network issue.
