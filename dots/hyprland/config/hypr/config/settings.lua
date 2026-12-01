-- Temporary trial: set false to immediately disable all animations.
local fastAnimations = true

hl.config({
  general = {
    layout = "dwindle", border_size = 1,
    -- Hyprland applies the inner gap to each neighbour: 1 + 1 = 2.
    gaps_in = 1, gaps_out = 0, float_gaps = 0, resize_on_border = true,
    col = { active_border = "rgb(b8b8b8)", inactive_border = "rgb(444444)" },
  },
  decoration = {
    rounding = 0, active_opacity = 1, inactive_opacity = 1, fullscreen_opacity = 1,
    blur = { enabled = false }, shadow = { enabled = false },
  },
  animations = { enabled = fastAnimations },
  input = {
    kb_layout = "us,ru", kb_options = "grp:win_space_toggle", accel_profile = "flat",
    touchpad = { natural_scroll = true, tap_to_click = true,
      disable_while_typing = false },
  },
  misc = {
    font_family = "JetBrains Mono", disable_hyprland_logo = true,
    disable_splash_rendering = true, background_color = "rgb(000000)",
    focus_on_activate = false,
  },
})

-- Start from disabled animation branches; opt in only to these two transitions.
if fastAnimations then
  hl.animation({ leaf = "global", enabled = false })
  hl.curve("minimalQuick", { type = "bezier", points = { {0.2, 0.8}, {0.2, 1.0} } })
  hl.animation({ leaf = "windowsIn", enabled = true, speed = 1.0,
    bezier = "minimalQuick", style = "popin 98%" })
  hl.animation({ leaf = "workspaces", enabled = true, speed = 1.2,
    bezier = "minimalQuick", style = "slide 10%" })
end
