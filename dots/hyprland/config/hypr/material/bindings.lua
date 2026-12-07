hl.bind("SUPER + W", hl.dsp.exec_cmd([[python3 "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/material/wallpaper_picker.py"]]))
hl.bind("SUPER + SHIFT + W", hl.dsp.exec_cmd([[python3 "${XDG_CONFIG_HOME:-$HOME/.config}/waybar/popups.py" themes]]))
hl.bind("SUPER + I", hl.dsp.exec_cmd([[python3 "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/material/settings.py"]]))
