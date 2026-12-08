#!/usr/bin/env python3
"""Small transient Wayland windows; no process remains after closing them."""
import datetime as dt
import json
import locale
import math
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
import cairo

# Keep these popup labels and calendar names in English without changing the session.
os.environ["LC_ALL"] = "C.UTF-8"
os.environ["LANGUAGE"] = "en"
locale.setlocale(locale.LC_ALL, "C.UTF-8")

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_foreign("cairo")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell as Layer
from github_activity import load
from timekeeper import Timekeeper, duration_text
import server_status
from material_surface import draw_surface, flower
from system_stats import add_stats
import palettes

CSS = Path(__file__).with_name("popups.css").read_bytes() + b"\n" + Path(__file__).with_name("colors.css").read_bytes()


def command(args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=8)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Command failed")
    return result.stdout


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def rounded_rect(cr, x, y, width, height, radius):
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, math.pi * 1.5)
    cr.close_path()


def draw_power_icon(cr, kind, size, color, background):
    """Draw the same soft geometric language used by Homelet Settings."""
    c, r = size / 2, size * 0.34
    cr.set_line_width(max(1.5, size * 0.085))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_source_rgb(*rgb(color))
    if kind == "settings":
        flower(cr, c, c, r * 1.18, 6)
        cr.set_source_rgb(*rgb(background))
        cr.arc(c, c, r * 0.30, 0, math.tau)
        cr.fill()
    elif kind == "lock":
        width, height = size * 0.56, size * 0.40
        x, y = (size - width) / 2, size * 0.44
        rounded_rect(cr, x, y, width, height, size * 0.10)
        cr.stroke()
        cr.arc(c, y, size * 0.17, math.pi, math.tau)
        cr.stroke()
        cr.arc(c, y + height * 0.50, size * 0.055, 0, math.tau)
        cr.fill()
    elif kind == "reboot":
        start, end = -math.pi * 0.28, math.pi * 1.24
        cr.arc(c, c, r, start, end)
        cr.stroke()
        x, y = c + r * math.cos(start), c + r * math.sin(start)
        tangent = start - math.pi / 2
        for offset in (-0.55, 0.55):
            cr.move_to(x, y)
            cr.line_to(x - size * 0.15 * math.cos(tangent + offset),
                       y - size * 0.15 * math.sin(tangent + offset))
        cr.stroke()
    elif kind == "power":
        cr.arc(c, c, r, -math.pi / 3, math.pi * 4 / 3)
        cr.stroke()
        cr.move_to(c, size * 0.16)
        cr.line_to(c, c + r * 0.18)
        cr.stroke()
    elif kind == "cancel":
        span = size * 0.20
        cr.move_to(c - span, c - span)
        cr.line_to(c + span, c + span)
        cr.move_to(c + span, c - span)
        cr.line_to(c - span, c + span)
        cr.stroke()


def power_badge(cr, kind, size, colors):
    """Paint a rounded accent tile and the requested icon inside it."""
    background, accent = colors[1], colors[3]
    rounded_rect(cr, 0, 0, size, size, size * 0.34)
    cr.set_source_rgb(*rgb(background))
    cr.fill()
    cr.save()
    cr.translate(size * 0.16, size * 0.16)
    draw_power_icon(cr, kind, size * 0.68, accent, background)
    cr.restore()
    return False


def backlight():
    """Read the primary backlight with brightnessctl as (device, percent)."""
    row = command(["brightnessctl", "-m"]).strip().splitlines()
    if not row:
        raise ValueError("No backlight device found")
    fields = row[0].split(",")
    if len(fields) < 5:
        raise ValueError("Could not read brightness")
    return fields[0], max(1, min(100, int(fields[3].rstrip("%"))))


class Popup(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="local.minimalhyprland.Popups", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = None
        self.mode = None
        self.connect("command-line", self.activate_command)

    def activate_command(self, app, invocation):
        mode = invocation.get_arguments()[-1]
        if mode not in ("volume", "brightness", "power", "calendar", "github", "clock", "ssh", "cpu", "memory", "themes"):
            return 2
        if self.window and self.mode == mode:
            self.window.destroy()
            return 0
        if self.window:
            self.window.destroy()
        self.mode = mode
        win = Gtk.ApplicationWindow(application=self, title="Homelet " + mode)
        self.window = win
        win.set_decorated(False)
        visual = win.get_screen().get_rgba_visual()
        if visual:
            win.set_visual(visual)
        win.set_app_paintable(True)
        win.connect("draw", self.draw_surface)
        win.set_resizable(False)
        Layer.init_for_window(win)
        Layer.set_namespace(win, "minimal-popup")
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        Layer.set_anchor(win, Layer.Edge.TOP, True)
        # Layer-shell already accounts for the panel's exclusive zone.
        Layer.set_margin(win, Layer.Edge.TOP, 12)
        if mode not in ("calendar", "clock"):
            Layer.set_anchor(win, Layer.Edge.RIGHT, True)
            Layer.set_margin(win, Layer.Edge.RIGHT, 12)
        win.connect("key-press-event", lambda w, e: w.destroy() if e.keyval == Gdk.KEY_Escape else False)
        win.connect("destroy", self.closed)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(20)
        win.add(box)
        header = Gtk.Box(spacing=12)
        title = {"volume": "Volume", "brightness": "Brightness", "power": "System", "calendar": "Calendar", "github": "GitHub", "clock": "Timer / Stopwatch", "ssh": "Server", "cpu": "Processor", "memory": "Memory", "themes": "Colors"}[mode]
        emblem = Gtk.Label(label="✦")
        emblem.get_style_context().add_class("popup-emblem")
        header.pack_start(emblem, False, False, 0)
        heading = Gtk.Label(label=title, xalign=0)
        heading.get_style_context().add_class("popup-title")
        header.pack_start(heading, True, True, 0)
        close = Gtk.Button(label="×")
        close.get_style_context().add_class("close")
        close.connect("clicked", lambda _: win.destroy())
        header.pack_end(close, False, False, 0)
        box.pack_start(header, False, False, 0)
        status = Gtk.Label(xalign=0, wrap=True)
        status.set_max_width_chars(62)
        self.status = status
        try:
            getattr(self, mode)(box)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            status.set_text(str(error))
        box.pack_end(status, False, False, 0)
        win.show_all()
        return 0

    draw_surface = staticmethod(draw_surface)

    def closed(self, win):
        if self.window == win:
            self.window = None

    def safe(self, args):
        try:
            command(args)
            self.status.set_text("")
            return True
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            self.status.set_text(str(error))
            return False

    def power_button(self, label, callback, icon):
        button = Gtk.Button()
        button.get_style_context().add_class("power-action")
        button.set_hexpand(True)
        content = Gtk.Box(spacing=12)
        art = Gtk.DrawingArea()
        art.set_size_request(32, 32)
        art.set_valign(Gtk.Align.CENTER)
        colors = palettes.PALETTES[palettes.selected()]
        art.connect(
            "draw",
            lambda _area, cr, kind=icon, palette=colors: power_badge(cr, kind, 32, palette),
        )
        content.pack_start(art, False, False, 0)
        content.pack_start(Gtk.Label(label=label, xalign=0), True, True, 0)
        button.add(content)
        button.connect("clicked", callback)
        return button

    def cpu(self, box):
        add_stats(box,self.window,'cpu')

    def memory(self, box):
        add_stats(box,self.window,'memory')

    def themes(self, box):
        current = palettes.selected()
        for name,(label,surface,raised,accent,text,muted) in palettes.PALETTES.items():
            button=Gtk.Button()
            row=Gtk.Box(spacing=12)
            swatch=Gtk.DrawingArea();swatch.set_size_request(22,22)
            def paint(widget,cr,hexcolor=accent):
                import math
                cr.set_source_rgb(*(int(hexcolor[i:i+2],16)/255 for i in (1,3,5)))
                flower(cr,11,11,10,6);return False
            swatch.connect('draw',paint);row.pack_start(swatch,False,False,0)
            row.pack_start(Gtk.Label(label=label+('  ✓' if name==current else ''),xalign=0),True,True,0)
            button.add(row)
            provider=Gtk.CssProvider()
            provider.load_from_data(f'button {{ background: {raised}; }} button label {{ color: {accent}; }}'.encode())
            button.get_style_context().add_provider(provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
            def choose(_,key=name):
                if getattr(self,'palette_busy',False):return
                self.palette_busy=True;self.hold();window=self.window;status=self.status
                box.set_sensitive(False);status.set_text('Applying colors…')
                def done(error):
                    self.palette_busy=False
                    if self.window is window:
                        if error:box.set_sensitive(True);status.set_text(error)
                        else:window.destroy()
                    self.release();return False
                def work():
                    try:palettes.apply(key);error=None
                    except (OSError,subprocess.SubprocessError) as exc:error=str(exc)
                    GLib.idle_add(done,error)
                threading.Thread(target=work,daemon=True).start()
            button.connect('clicked',choose);box.pack_start(button,False,False,0)
        box.set_size_request(320,-1)

    def volume(self, box):
        value = command(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
        match = re.search(r"(\d+)%", value)
        if not match:
            raise ValueError("Could not read volume")
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        scale.set_size_request(280, -1)
        scale.set_digits(0)
        scale.set_draw_value(False)
        scale.set_value(min(100, int(match[1])))
        hero = Gtk.Box(spacing=18)
        hero.get_style_context().add_class("volume-hero")
        emblem = Gtk.DrawingArea(); emblem.set_size_request(96,96)
        def paint_volume(widget, cr):
            import math
            cr.set_source_rgb(.68,.68,.68)
            flower(cr,48,48,42,8,scale.get_value()/100*math.pi/2)
            cr.set_source_rgb(.12,.12,.12)
            cr.arc(48,48,13,0,math.tau);cr.fill()
            return False
        emblem.connect("draw",paint_volume)
        hero.pack_start(emblem,False,False,0)
        readout = Gtk.Label(label=f"{round(scale.get_value())}%")
        readout.get_style_context().add_class("volume-value")
        hero.pack_start(readout,True,True,0)
        box.pack_start(hero,False,False,0)
        pending = [None]

        def apply():
            pending[0] = None
            self.safe(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{round(scale.get_value())}%"])
            return False

        def changed(widget):
            readout.set_text(f"{round(scale.get_value())}%"); emblem.queue_draw()
            if pending[0]:
                GLib.source_remove(pending[0])
            pending[0] = GLib.timeout_add(60, apply)

        def cleanup(widget):
            if pending[0]:
                GLib.source_remove(pending[0])
                pending[0] = None

        scale.connect("value-changed", changed)
        scale.connect("destroy", cleanup)
        box.pack_start(scale, False, False, 0)
        muted = ["yes" in command(["pactl","get-sink-mute","@DEFAULT_SINK@"]).lower()]
        mute = Gtk.Button(label="Unmute" if muted[0] else "Mute")
        def toggle(_):
            if self.safe(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]):
                muted[0] = not muted[0]; mute.set_label("Unmute" if muted[0] else "Mute")
        mute.connect("clicked", toggle)
        box.pack_start(mute, False, False, 0)

    def brightness(self, box):
        device, value = backlight()
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1)
        scale.set_size_request(280, -1)
        scale.set_digits(0)
        scale.set_draw_value(False)
        scale.set_value(value)
        hero = Gtk.Box(spacing=18)
        hero.get_style_context().add_class("volume-hero")
        emblem = Gtk.DrawingArea(); emblem.set_size_request(96,96)
        def paint_brightness(widget, cr):
            import math
            cr.set_source_rgb(.68,.68,.68)
            flower(cr,48,48,42,8,scale.get_value()/100*math.pi/2)
            cr.set_source_rgb(.12,.12,.12)
            cr.arc(48,48,13,0,math.tau);cr.fill()
            return False
        emblem.connect("draw", paint_brightness)
        hero.pack_start(emblem,False,False,0)
        readout = Gtk.Label(label=f"{round(scale.get_value())}%")
        readout.get_style_context().add_class("volume-value")
        hero.pack_start(readout,True,True,0)
        box.pack_start(hero,False,False,0)
        pending = [None]

        def apply():
            pending[0] = None
            self.safe(["brightnessctl", "set", f"{round(scale.get_value())}%"])
            return False

        def changed(widget):
            readout.set_text(f"{round(scale.get_value())}%"); emblem.queue_draw()
            if pending[0]:
                GLib.source_remove(pending[0])
            pending[0] = GLib.timeout_add(60, apply)

        def cleanup(widget):
            if pending[0]:
                GLib.source_remove(pending[0])
                pending[0] = None

        scale.connect("value-changed", changed)
        scale.connect("destroy", cleanup)
        box.pack_start(scale, False, False, 0)
        presets = Gtk.Box(spacing=6, homogeneous=True)
        for label, level in [("Dim", 25), ("Normal", 60), ("Bright", 100)]:
            preset = Gtk.Button(label=label)
            preset.connect("clicked", lambda _, level=level: scale.set_value(level))
            presets.pack_start(preset, False, False, 0)
        box.pack_start(presets, False, False, 0)
        caption = Gtk.Label(label=device.replace("_", " "), xalign=0)
        caption.get_style_context().add_class("muted")
        box.pack_start(caption, False, False, 0)

    def power(self, box):
        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        reveal = Gtk.Revealer()
        reveal.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        reveal.set_transition_duration(220)
        reveal.add(actions)
        box.pack_start(reveal, False, False, 0)
        GLib.idle_add(lambda: reveal.set_reveal_child(True))
        icons = {"settings": "settings", "lock": "lock", "reboot": "reboot", "poweroff": "power"}
        for label, action in [("Settings", "settings"), ("Lock", "lock"), ("Reboot", "reboot"), ("Power off", "poweroff")]:
            button = self.power_button(
                label,
                lambda _button, value=action: self.power_action(_button, value, actions),
                icons[action],
            )
            actions.pack_start(button, False, True, 0)

    def power_action(self, button, action, actions):
        if action == "settings":
            script=Path(os.getenv("XDG_CONFIG_HOME",Path.home()/".config"))/"hypr/material/settings.py"
            subprocess.Popen([sys.executable,str(script)],start_new_session=True);self.window.destroy();return
        if action == "lock":
            try:
                subprocess.Popen(["bash", str(Path(os.getenv("XDG_CONFIG_HOME", Path.home()/".config"))/"hypr/material/lock.sh")], start_new_session=True)
                self.window.destroy()
            except OSError as error:
                self.status.set_text(str(error))
            return
        for child in actions.get_children():
            child.destroy()
        cancel = self.power_button("Cancel", lambda _: self.window.destroy(), "cancel")
        confirm = self.power_button(
            "Confirm " + ("reboot" if action == "reboot" else "power off"),
            lambda button: self.confirm_power(button, action, actions),
            "reboot" if action == "reboot" else "power",
        )
        actions.pack_start(cancel, False, True, 0)
        actions.pack_start(confirm, False, True, 0)
        actions.show_all()
        cancel.grab_focus()

    def confirm_power(self, button, action, actions):
        # Only an explicit confirmation reaches this method. Never execute on preview.
        actions.set_sensitive(False)
        self.status.set_text("Restarting…" if action == "reboot" else "Powering off…")
        spinner = Gtk.Spinner(); spinner.start()
        actions.pack_start(spinner, False, False, 0); spinner.show()
        win = self.window
        def finish(error):
            if self.window != win: return False
            spinner.stop()
            if error:
                self.status.set_text(error); actions.set_sensitive(True)
            return False
        def run():
            try: command(["systemctl", action]); error = ""
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc: error = str(exc)
            GLib.idle_add(finish, error)
        def begin():
            if self.window == win:
                threading.Thread(target=run, daemon=True).start()
            return False
        GLib.timeout_add(220, begin)

    def calendar(self, box):
        calendar = Gtk.Calendar()
        calendar.set_display_options(Gtk.CalendarDisplayOptions.SHOW_HEADING | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES | Gtk.CalendarDisplayOptions.SHOW_WEEK_NUMBERS)
        calendar.mark_day(dt.date.today().day)
        box.pack_start(calendar, False, False, 0)

    def clock(self, box):
        keeper = Timekeeper()
        notebook = Gtk.Notebook()
        box.pack_start(notebook, False, False, 0)
        timer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        timer.set_border_width(8)
        watch = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        watch.set_border_width(8)
        notebook.append_page(timer, Gtk.Label(label="Timer"))
        notebook.append_page(watch, Gtk.Label(label="Stopwatch"))
        countdown = Gtk.Label(label="00:00:00")
        countdown.get_style_context().add_class("time-display")
        timer.pack_start(countdown, False, False, 0)
        inputs = Gtk.Box(spacing=6)
        minutes = Gtk.SpinButton.new_with_range(0, 1439, 1)
        minutes.set_value(5)
        seconds = Gtk.SpinButton.new_with_range(0, 59, 1)
        inputs.pack_start(minutes, False, False, 0)
        inputs.pack_start(Gtk.Label(label="min"), False, False, 0)
        inputs.pack_start(seconds, False, False, 0)
        inputs.pack_start(Gtk.Label(label="sec"), False, False, 0)
        timer.pack_start(inputs, False, False, 0)
        controls = Gtk.Box(spacing=6)
        start = Gtk.Button(label="Start")
        cancel = Gtk.Button(label="Cancel / reset")
        controls.pack_start(start, True, True, 0)
        controls.pack_start(cancel, True, True, 0)
        timer.pack_start(controls, False, False, 0)
        elapsed = Gtk.Label(label="00:00:00")
        elapsed.get_style_context().add_class("time-display")
        watch.pack_start(elapsed, False, False, 0)
        watch_buttons = Gtk.Box(spacing=6)
        toggle = Gtk.Button(label="Start")
        reset = Gtk.Button(label="Reset")
        watch_buttons.pack_start(toggle, True, True, 0)
        watch_buttons.pack_start(reset, True, True, 0)
        watch.pack_start(watch_buttons, False, False, 0)

        def update():
            remaining = keeper.remaining()
            countdown.set_text(duration_text(remaining))
            start.set_sensitive(not remaining)
            inputs.set_sensitive(not remaining)
            cancel.set_sensitive(keeper.data['timer'] is not None)
            elapsed.set_text(duration_text(keeper.elapsed()))
            toggle.set_label("Pause" if keeper.data['stopwatch']['started'] is not None else "Start")
            return True

        def action(callback):
            try:
                callback()
                self.status.set_text("Keeps running when this window is closed.")
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                self.status.set_text(str(error))
            update()

        start.connect("clicked", lambda _: action(lambda: keeper.start_timer(minutes.get_value_as_int() * 60 + seconds.get_value_as_int())))
        cancel.connect("clicked", lambda _: action(keeper.cancel_timer))
        toggle.connect("clicked", lambda _: action(keeper.toggle_stopwatch))
        reset.connect("clicked", lambda _: action(keeper.reset_stopwatch))
        update()
        source = GLib.timeout_add_seconds(1, update)
        notebook.connect("destroy", lambda _: GLib.source_remove(source))

    def ssh(self, box):
        self.window.get_style_context().add_class("server-popup")
        box.set_border_width(18)
        box.set_size_request(520, -1)
        settings = Path(__file__).with_name("ssh.json")
        try:
            config = server_status.load_config(settings)
        except (OSError, ValueError) as error:
            raise ValueError(f"Cannot read {settings.name}: {error}") from None
        endpoint = config.get("agent_url") or f"{config.get('host', '')}:{config.get('port', 22)}"
        endpoint_label = Gtk.Label(label=endpoint, xalign=0, wrap=True)
        endpoint_label.set_selectable(True)
        endpoint_label.set_max_width_chars(72)
        box.pack_start(endpoint_label, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_height(True)
        scroller.set_max_content_height(560)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        content.set_border_width(2)
        scroller.add(content)
        box.pack_start(scroller, True, True, 0)

        refresh = Gtk.Button(label="Refresh")
        box.pack_start(refresh, False, False, 0)
        win = self.window

        def section(title):
            label = Gtk.Label(label=title.upper(), xalign=0)
            label.get_style_context().add_class("section")
            content.pack_start(label, False, False, 0)

        def row(name, value, cls=None):
            line = Gtk.Box(spacing=12)
            key = Gtk.Label(label=name, xalign=0)
            key.get_style_context().add_class("muted")
            key.set_size_request(96, -1)
            val = Gtk.Label(label=str(value), xalign=0, wrap=True)
            val.set_selectable(True)
            val.set_max_width_chars(72)
            if cls:
                val.get_style_context().add_class(cls)
            line.pack_start(key, False, False, 0)
            line.pack_start(val, True, True, 0)
            content.pack_start(line, False, False, 0)

        def note(text):
            label = Gtk.Label(label=text, xalign=0, wrap=True)
            label.get_style_context().add_class("muted")
            label.set_selectable(True)
            label.set_max_width_chars(72)
            content.pack_start(label, False, False, 0)

        def clear():
            for child in content.get_children():
                child.destroy()

        def meter(parent, title, value, detail):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            card.get_style_context().add_class("metric-card")
            card.pack_start(Gtk.Label(label=title, xalign=0), False, False, 0)
            label = Gtk.Label(label=server_status.percent(value), xalign=0)
            label.get_style_context().add_class("metric-value")
            card.pack_start(label, False, False, 0)
            bar = Gtk.ProgressBar()
            bar.set_fraction(max(0, min(1, float(value or 0) / 100)))
            if value is not None and float(value) >= 75:
                bar.get_style_context().add_class("critical" if float(value) >= 90 else "warn")
            card.pack_start(bar, False, False, 0)
            label = Gtk.Label(label=detail, xalign=0, wrap=True)
            label.get_style_context().add_class("muted")
            card.pack_start(label, False, False, 0)
            parent.pack_start(card, True, True, 0)

        def render(status):
            clear()
            host = status.get("host") or {}
            cpu = status.get("cpu") or {}
            memory = status.get("memory") or {}
            docker = status.get("docker") or {}
            heading = host.get("hostname") or config.get("host") or "Server"
            meta = [heading]
            if host.get("os"):
                meta.append(host["os"])
            if host.get("kernel"):
                meta.append("kernel " + host["kernel"])
            if host.get("arch"):
                meta.append(host["arch"])
            note(" · ".join(meta))

            cards = Gtk.Box(spacing=10, homogeneous=True)
            meter(cards, "CPU", cpu.get("percent"), f"{cpu.get('cores', 0)} cores")
            meter(cards, "MEMORY", memory.get("percent"), server_status.format_bytes(memory.get("used")))
            disks = (status.get("disk") or {}).get("filesystems") or []
            root_disk = next((d for d in disks if d.get("mount") == "/"), disks[0] if disks else {})
            meter(cards, "DISK", root_disk.get("percent"), server_status.format_bytes(root_disk.get("used")))
            content.pack_start(cards, False, False, 8)
            section("CPU")
            row("Usage", f"{server_status.percent(cpu.get('percent'))} · {cpu.get('cores', 0)} cores")
            if cpu.get("model"):
                row("Model", cpu["model"])
            load = host.get("load") or []
            if len(load) >= 3:
                row("Load", " / ".join(f"{float(value):.2f}" for value in load[:3]))
            if cpu.get("temperature_c") is not None:
                row("Temp", f"{float(cpu['temperature_c']):.1f} °C")
            cores = cpu.get("per_core") or []
            if cores:
                if len(cores) <= 16:
                    row("Cores", "  ".join(f"{value:.0f}%" for value in cores))
                else:
                    row("Cores", f"avg {sum(cores) / len(cores):.0f}% · max {max(cores):.0f}%")

            section("Memory")
            row("RAM", f"{server_status.format_bytes(memory.get('used'))} / "
                      f"{server_status.format_bytes(memory.get('total'))} "
                      f"({server_status.percent(memory.get('percent'))})")
            if memory.get("available") is not None:
                row("Available", server_status.format_bytes(memory.get("available")))
            swap = memory.get("swap") or {}
            if swap.get("total"):
                row("Swap", f"{server_status.format_bytes(swap.get('used'))} / "
                           f"{server_status.format_bytes(swap.get('total'))} "
                           f"({server_status.percent(swap.get('percent'))})")

            section("Disk")
            disks = (status.get("disk") or {}).get("filesystems") or []
            for disk in disks[:8]:
                usage = float(disk.get("percent") or 0)
                row(disk.get("mount", "?"),
                    f"{server_status.percent(usage)} · {server_status.format_bytes(disk.get('used'))} / "
                    f"{server_status.format_bytes(disk.get('total'))}",
                    "critical" if usage >= 90 else "warn" if usage >= 75 else None)
            if not disks:
                note("No host filesystems reported.")

            section("Network")
            interfaces = (status.get("network") or {}).get("interfaces") or []
            for item in interfaces[:4]:
                row(item.get("name", "?"),
                    f"↓ {server_status.format_rate(item.get('rx_bytes_per_second'))}  "
                    f"↑ {server_status.format_rate(item.get('tx_bytes_per_second'))} · "
                    f"{server_status.format_bytes(item.get('rx_bytes'))} / "
                    f"{server_status.format_bytes(item.get('tx_bytes'))}")
            if not interfaces:
                note("No host interfaces reported.")

            section("Docker")
            if docker.get("available"):
                if docker.get("server_version"):
                    row("Version", docker["server_version"])
                row("Containers", f"{docker.get('running', 0)} running · {docker.get('paused', 0)} paused · "
                                  f"{docker.get('stopped', 0)} stopped · {docker.get('total', 0)} total")
                containers = docker.get("containers") or []
                for container in containers[:14]:
                    state = str(container.get("status") or container.get("state") or "")
                    if container.get("health") and f"({container['health']})" not in state:
                        state += f" ({container['health']})"
                    project = container.get("project")
                    if project and container.get("service"):
                        project += "/" + container["service"]
                    detail = " · ".join(filter(None, [project, container.get("image"), state]))
                    row(container.get("name", "?"), detail,
                        None if container.get("state") == "running" else "stopped")
                if len(containers) > 14:
                    note(f"+{len(containers) - 14} more containers")
            else:
                note("Docker: " + (docker.get("error") or "unavailable"))
                note("Mount /var/run/docker.sock into the agent to list containers.")

            section("Host")
            row("Uptime", server_status.format_duration(host.get("uptime_seconds")))
            processes = host.get("processes") or {}
            if processes.get("total"):
                row("Processes", f"{processes.get('running', 0)} running · {processes.get('total')} total")
            agent = status.get("agent") or {}
            if agent.get("version"):
                row("Agent", f"{agent['version']} · sample {server_status.format_duration(agent.get('sample_interval'))}")
            content.show_all()

        def finish(status, failure, fallback):
            if self.window != win:
                return False
            if status is not None:
                render(status)
                generated = (status.get("agent") or {}).get("generated_at")
                self.status.set_text("Updated " + generated.replace("T", " ").replace("Z", " UTC") if generated else "")
            else:
                clear()
                note("Agent request failed: " + str(failure))
                if fallback:
                    section("SSH fallback")
                    note(fallback)
                if "not configured" in str(failure):
                    note(f"Run server_status.py --pair <agent_url> or set agent_url in {settings.name}.")
                elif "token" in str(failure).lower():
                    note("Token rejected: re-run server_status.py --pair or update agent.token.")
                else:
                    note("Check the agent container and firewall; re-run server_status.py --pair.")
                content.show_all()
                ssh_up = bool(fallback) and "Status:" in fallback and "Status: unreachable" not in fallback
                self.status.set_text("Agent unavailable · SSH reachable" if ssh_up else "Agent unavailable")
            refresh.set_sensitive(True)
            return False

        def start(_=None):
            refresh.set_sensitive(False)
            if not content.get_children():
                note("Loading server metrics…")
            content.show_all()
            self.status.set_text("")

            def worker():
                try:
                    GLib.idle_add(finish, server_status.fetch(config), None, None)
                except (OSError, ValueError) as error:
                    GLib.idle_add(finish, None, error, server_status.fallback_ssh(config))
                except Exception as error:  # keep the popup usable on malformed data
                    GLib.idle_add(finish, None, error, None)

            threading.Thread(target=worker, daemon=True).start()

        def tick():
            if self.window != win:
                return False
            if refresh.get_sensitive():
                start()
            return True

        refresh.connect("clicked", start)
        timer = GLib.timeout_add_seconds(15, tick)
        win.connect("destroy", lambda _: GLib.source_remove(timer))
        start()

    def github(self, box):
        settings = Path(__file__).with_name("github.json")
        username = json.loads(settings.read_text())["username"]
        heading = Gtk.Label(label=username + " · loading…", xalign=0)
        box.pack_start(heading, False, False, 0)
        grid = Gtk.Grid(column_spacing=2, row_spacing=2)
        box.pack_start(grid, False, False, 0)
        win = self.window

        def render(data, stale, error):
            if self.window != win:
                return False
            if error:
                heading.set_text(username + " · data unavailable")
                self.status.set_text(error)
                return False
            days = data["days"]
            end = dt.date.fromisoformat(max(days))
            start = end - dt.timedelta(days=364)
            start -= dt.timedelta(days=(start.weekday() + 1) % 7)
            for date, level in sorted(days.items()):
                day = dt.date.fromisoformat(date)
                if day < start or day > end:
                    continue
                offset = (day - start).days
                square = Gtk.DrawingArea()
                square.set_size_request(9, 9)
                square.set_tooltip_text(f"{date}: activity level {level}/4")
                square.connect("draw", self.draw_square, level)
                grid.attach(square, offset // 7, offset % 7, 1, 1)
            stamp = dt.datetime.fromtimestamp(data['fetched']).strftime('%d %b %H:%M')
            heading.set_text(username + " · contributions over the past year")
            self.status.set_text(("Cached · offline · " if stale else "Updated ") + stamp + "\nGitHub · brightness = activity level")
            grid.show_all()
            return False

        def fetch():
            try:
                data, stale = load(username)
                GLib.idle_add(render, data, stale, None)
            except (OSError, ValueError, KeyError, TypeError) as error:
                GLib.idle_add(render, None, False, str(error))
        threading.Thread(target=fetch, daemon=True).start()

    @staticmethod
    def draw_square(widget, cr, level):
        color = ["2d2d2d", "474747", "6a6a6a", "959595", "c5c5c5"][int(level)]
        cr.set_source_rgb(*(int(color[i:i+2], 16) / 255 for i in (0, 2, 4)))
        cr.rectangle(1, 1, widget.get_allocated_width()-2, widget.get_allocated_height()-2)
        cr.fill()
        return False


if __name__ == "__main__":
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    display = Gdk.Screen.get_default()
    if display is None:
        print("No graphical display available", file=sys.stderr)
        sys.exit(1)
    Gtk.StyleContext.add_provider_for_screen(display, css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    sys.exit(Popup().run(sys.argv))
