# Minimal Hyprland

Install with [Homelet](../../installers/homelet/README.md) from the repository root: `bash install.sh`. The wizard generates your GitHub, server, weather, monitor and application settings.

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
Homelet lets you select Zen or Firefox and a file manager for the bindings.

## Installation and recovery

From the repository root:

```sh
bash install.sh
# Inspect the wizard's plan without applying it:
bash install.sh --dry-run
# Undo a Homelet installation:
python3 homelet.py --restore
```

Choose the dots component in Homelet. Existing user configs are backed up;
new links point into a personal release under XDG data, independently of this
checkout. The wrapper `dots/hyprland/install.sh` opens the same wizard.
SDDM is optional; its theme does not enable a display manager.
See the [installer guide](../../installers/homelet/README.md) for packages,
profiles, backups and the limits of rollback.

`uninstall.sh` in this folder is only for recovering older installations made
by the former standalone installer. It uses their saved manifest under
`~/.local/state/minimal-hyprland`; it is not the Homelet uninstaller.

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
hold their normal native configuration files. Edit the installed files in
`~/.config/` for local tweaks; edit this checkout when developing shared defaults.

`config/hypr/host.lua` is ignored by Git and holds local monitor overrides.
Homelet can generate it; `config/hypr/host.example.lua` documents the format.
Without an override, displays use their preferred mode, automatic placement
and scale 1. Use `hyprctl monitors` to determine names and modes.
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

## Validation

Run `python3 installers/homelet/tests/test_installer.py` from the repository
root to exercise temporary installs and rollback. With Hyprland installed,
these tests also validate generated Lua configs. Hardware controls, Wayland
interaction and sleep/resume need a check in a real desktop session.

### Weather

Waybar shows the configured location’s temperature using [Open-Meteo](https://open-meteo.com/).
Hover for apparent temperature, wind and the data timestamp. One small Python
script runs every 30 minutes with a 10-second request timeout, without an API key
or additional daemon. Offline/unavailable data is shown as `--°C`. Coordinates
are sent to Open-Meteo. Edit `config/waybar/weather.json` to change the city.
Homelet asks for the location or disables this module. The ignored local file
uses the format in `weather.example.json`.

### Panel popups

The center reads `Date | Time | Weather`. Click the date for a month calendar.
Click `VOL` for a compact 0–100% volume slider; right-click still toggles mute.
`PWR` opens lock/reboot/power-off buttons, with confirmation for the last two.
`GH` shows the public contribution calendar for the username in the ignored
`config/waybar/github.json` file (`{"username": "your-login"}`). Homelet creates
this file from your input. White/grey squares show GitHub's contribution levels.

All popups share one small GTK3 / gtk-layer-shell application using already
installed libraries. Close with Esc, ×, or the same panel button. No popup process
stays running after its window closes. Failures are shown inside the window.

GitHub data is requested directly from the public GitHub contribution page only
when opened and cached for six hours under `~/.cache/minimal-hyprland`. No token
or third-party API is used. An old cache can be shown offline. This HTML endpoint
is not a stable API; a layout change will show an error instead of inventing data.
An empty username in Homelet disables the GitHub button.

Panel menus, popup labels, calendar names and notifications use English. The
system tray is intentionally omitted; WIFI, BT, VOL and PWR provide direct controls.

Small monochrome Nerd Font symbols identify the right-hand indicators; hover
for English labels. Numbers remain JetBrains Mono. Homelet includes Symbols Nerd Font Mono among the dependencies.
An existing Iosevka Nerd Font can also supply the icons. Icons add no background processes.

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

### Server status (SSH and agent)

The right-hand `SSH` module reads `config/waybar/ssh.json` (ignored by Git).
With only `host` and `port`, it keeps the original behavior: one TCP connection,
an SSH banner check and the same details in the popup. No login is attempted.

For CPU, RAM, disks, network, temperature and Docker containers, deploy
[`apps/server-agent`](../../apps/server-agent/README.md) on the server. Then pair
the widget from the laptop:

```sh
python3 ~/.config/waybar/server_status.py --pair http://server.example.org:8787
```

It asks for the token, verifies the agent and writes `ssh.json` plus a private
`agent.token` (mode `600`). `agent_url` is the HTTP agent address, not SSH;
`host` and `port` remain for the fallback banner check. Inline `token`,
`token_file`, `token_command` and `HOMELET_AGENT_TOKEN` are also supported. The
panel then shows CPU, memory and the running-container count. Click it for a detailed
popup with per-core load, memory/swap, filesystems, interface rates and the
container list. The popup can refresh on demand and lists running, paused and
stopped containers with image, status, health and Compose project/service.

The agent is polled once per 15-second Waybar interval over authenticated HTTP.
Data is collected by the agent every three seconds. If the agent is unreachable,
the widget dims and the popup falls back to the SSH banner check; `fallback` in
`ssh.json` can disable that. The agent never logs in over SSH and does not
change the server. `agent_url` accepts HTTP or HTTPS; set `verify_tls` to
`false` only for a self-signed certificate on a trusted network.

### Notification toggle

The bell next to Power toggles Mako's `do-not-disturb` mode. A crossed-out bell
with a grey background means notifications are paused; click again to resume.
All notification priorities, including timer and battery notifications, are
hidden while paused. Mako's on-notify hooks are disabled for that mode. This
controls Mako popups; sound played directly by an application is independent.
Notifications are not deleted: normal expiry/history rules still apply, and
unexpired notifications may appear after resuming. The mode resets when Mako
restarts. Other Mako modes are preserved.

The button checks the real Mako state every 10 seconds. Clicks signal all of the
current user's bars immediately after the change. If Mako/session D-Bus is
unavailable, the button shows `?` rather than claiming notifications are enabled.

For an existing installation using a separate copy of these dots, apply this
update from a normal desktop terminal:

```sh
python3 dots/hyprland/apply-notification-toggle.py --check
python3 dots/hyprland/apply-notification-toggle.py
```

The helper updates only Waybar's config/style, the Mako config and the new
notification/session scripts. It verifies the original files before writing, follows the
existing configuration symlinks, saves backups under the config directory and
reloads Mako/Waybar without starting duplicate processes. If those files have
other changes, it stops before modifying them; merge the update manually instead.
The original hashes in `notification-update.json` describe the pre-update copy.

### One-click development session

A small `</>` button sits immediately to the right of workspace numbers. Click it
to open or arrange this layout (these are workspaces, not physical monitors):

| Workspace | Applications |
| --- | --- |
| 1 | CLion |
| 2 | RustRover |
| 3 | Zen Browser and Telegram |
| 4 | Kitty and WezTerm |

Existing mapped windows of these apps are moved to their assigned workspace.
The script launches an app only when no matching window is present. It does not
close windows, tabs or projects. A runtime lock ignores additional clicks while
startup is in progress. Moves use `follow = false`; new processes use a silent
workspace rule and `no_initial_focus` to avoid switching through workspaces.

A temporary startup check also matches newly appearing windows by class, since
Toolbox launchers and already-running single-instance applications may not inherit
a process-based rule. It checks for up to 90 seconds, ending once all launched
apps have appeared and window creation has settled for five seconds. Each window
is placed once, so a subsequent manual move is respected. No watcher remains
running afterward. Missing programs or windows produce a notification and stderr
message; other available applications still start.

CLion/RustRover are discovered from PATH or standard JetBrains Toolbox scripts
and application directories. Homelet writes the chosen apps and workspaces to
`session.json`; see `session.example.json` for its format. It also keeps the
selected browser consistent with the Super+F binding.

Check commands without changing the desktop:

```sh
python3 "${XDG_CONFIG_HOME:-$HOME/.config}/waybar/workspace_session.py" --check
```

Apply to the active dotfiles from a normal desktop terminal:

```sh
python3 dots/hyprland/apply-workspace-launcher.py
```

This uses the same panel updater as the notification button. It accepts both the
original panel and the notification-button version, preserves backups and reloads
Waybar/Mako. Existing notification controls are retained. `--check` validates the
update without writing. Only the panel files/scripts are changed; Hyprland config
does not need new permanent window rules or a reload.

The helper is retained for older copies of the original panel. For a personalized
Homelet installation, rerun Homelet with the dots component instead; custom
profiles may intentionally differ from the legacy update hashes.

Fastfetch устанавливается вместе с дотсами: пакет `fastfetch` и сохранённый
конфиг `~/.config/fastfetch/config.jsonc` с белым логотипом Arch.

## Отдельная установка и регулярные обновления

```sh
bash dots/hyprland/install.sh
```

Мастер устанавливает только дотсы и их зависимости. Настройки сохраняются в
`~/.local/state/homelet/dots-settings.json` с закрытыми правами (учитывается
XDG_STATE_HOME). При первом запуске используются настройки прежнего общего
установщика, если они есть. Сохранённые город и координаты можно оставить без
повторного ввода. Для изменения настроек снова запусти команду без флагов.

Обновление после получения изменений репозитория:

```sh
git pull
bash dots/hyprland/install.sh --update
```

`--update --dry-run` показывает план; `--update --yes` пропускает итоговое
подтверждение. Настройки погоды, сервера, монитора и приложений берутся из
сохранённого плана. Ручные изменения управляемых конфигов заменяются, поэтому
персональные параметры меняй через мастер. Перед заменой создаётся резервная
копия; откат: `bash dots/hyprland/install.sh --restore`.
