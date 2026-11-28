#!/usr/bin/env python3
"""Small transient Wayland windows; no process remains after closing them."""
import datetime as dt
import json
import locale
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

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
from ssh_check import check as check_ssh

CSS = b"""
* { font-family: 'JetBrains Mono'; font-size: 12px; color: #ddd;
    border-radius: 0; box-shadow: none; text-shadow: none; background-image: none; }
window { background: #000; border: 1px solid #888; }
button { background: #000; border: 1px solid #444; padding: 5px 9px; }
button:hover, button:focus { background: #222; border-color: #bbb; }
scale trough { background: #444; min-height: 4px; }
scale highlight { background: #aaa; }
scale slider { background: #ddd; min-width: 9px; min-height: 14px; }
calendar { background: #000; color: #ddd; }
calendar:selected { background: #ddd; color: #000; }
calendar.header { background: #111; }
notebook, notebook header, spinbutton, entry { background: #000; color: #ddd; }
notebook tab { padding: 6px; }
notebook tab:checked { background: #222; }
spinbutton { border: 1px solid #444; }
.time-display { font-size: 26px; padding: 8px; }
"""


def command(args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=8)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Command failed")
    return result.stdout


class Popup(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="local.minimalhyprland.Popups", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = None
        self.mode = None
        self.connect("command-line", self.activate_command)

    def activate_command(self, app, invocation):
        mode = invocation.get_arguments()[-1]
        if mode not in ("volume", "power", "calendar", "github", "clock", "ssh"):
            return 2
        if self.window and self.mode == mode:
            self.window.destroy()
            return 0
        if self.window:
            self.window.destroy()
        self.mode = mode
        win = Gtk.ApplicationWindow(application=self, title="Minimal " + mode)
        self.window = win
        win.set_decorated(False)
        win.set_resizable(False)
        Layer.init_for_window(win)
        Layer.set_namespace(win, "minimal-popup")
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        Layer.set_anchor(win, Layer.Edge.TOP, True)
        Layer.set_margin(win, Layer.Edge.TOP, 28)
        if mode not in ("calendar", "clock"):
            Layer.set_anchor(win, Layer.Edge.RIGHT, True)
            Layer.set_margin(win, Layer.Edge.RIGHT, 6)
        win.connect("key-press-event", lambda w, e: w.destroy() if e.keyval == Gdk.KEY_Escape else False)
        win.connect("destroy", self.closed)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(10)
        win.add(box)
        header = Gtk.Box(spacing=12)
        title = {"volume": "Volume", "power": "System", "calendar": "Calendar", "github": "GitHub", "clock": "Timer / Stopwatch", "ssh": "SSH server"}[mode]
        header.pack_start(Gtk.Label(label=title, xalign=0), True, True, 0)
        close = Gtk.Button(label="×")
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

    def volume(self, box):
        value = command(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
        match = re.search(r"(\d+)%", value)
        if not match:
            raise ValueError("Could not read volume")
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        scale.set_size_request(280, -1)
        scale.set_digits(0)
        scale.set_value(min(100, int(match[1])))
        pending = [None]

        def apply():
            pending[0] = None
            self.safe(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{round(scale.get_value())}%"])
            return False

        def changed(widget):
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
        mute = Gtk.Button(label="Mute / unmute")
        mute.connect("clicked", lambda _: self.safe(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]))
        box.pack_start(mute, False, False, 0)

    def power(self, box):
        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        box.pack_start(actions, False, False, 0)
        for label, action in [("Lock", "lock"), ("Reboot", "reboot"), ("Power off", "poweroff")]:
            button = Gtk.Button(label=label)
            button.connect("clicked", self.power_action, action, actions)
            actions.pack_start(button, False, False, 0)

    def power_action(self, button, action, actions):
        if action == "lock":
            try:
                subprocess.Popen(["hyprlock"], start_new_session=True)
                self.window.destroy()
            except OSError as error:
                self.status.set_text(str(error))
            return
        for child in actions.get_children():
            child.destroy()
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda _: self.window.destroy())
        confirm = Gtk.Button(label="Confirm " + ("reboot" if action == "reboot" else "power off"))
        confirm.connect("clicked", lambda _: self.safe(["systemctl", action]))
        actions.pack_start(cancel, False, False, 0)
        actions.pack_start(confirm, False, False, 0)
        actions.show_all()
        cancel.grab_focus()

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
        settings = Path(__file__).with_name("ssh.json")
        config = json.loads(settings.read_text())
        host, port = str(config["host"]), int(config["port"])
        if not 1 <= port <= 65535:
            raise ValueError("Invalid port")
        endpoint = Gtk.Label(label=f"{host}:{port}", xalign=0)
        box.pack_start(endpoint, False, False, 0)
        result = Gtk.Label(label="Checking…", xalign=0)
        result.set_selectable(True)
        box.pack_start(result, False, False, 0)
        refresh = Gtk.Button(label="Check again")
        box.pack_start(refresh, False, False, 0)
        win = self.window

        def start(_=None):
            refresh.set_sensitive(False)
            result.set_text("Checking…")

            def finish(text):
                if self.window == win:
                    result.set_text(text)
                    refresh.set_sensitive(True)
                return False

            def worker():
                try:
                    text = check_ssh(host, port)
                except (OSError, ValueError) as error:
                    text = "Check failed: " + str(error)
                GLib.idle_add(finish, text)

            threading.Thread(target=worker, daemon=True).start()

        refresh.connect("clicked", start)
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
        shade = [0.10, 0.30, 0.50, 0.75, 1.0][int(level)]
        cr.set_source_rgb(shade, shade, shade)
        cr.paint()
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
