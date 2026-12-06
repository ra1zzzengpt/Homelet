"""Quiet geometric decoration shared by the desktop's GTK widgets."""
import math
import cairo
from gi.repository import Gtk


def flower(cr, x, y, radius, lobes=6, rotation=0):
    for i in range(181):
        angle = i * math.tau / 180
        r = radius * (0.86 + 0.14 * math.cos(lobes * angle))
        px, py = x + r * math.cos(angle + rotation), y + r * math.sin(angle + rotation)
        if i: cr.line_to(px, py)
        else: cr.move_to(px, py)
    cr.close_path()
    cr.fill()


def draw_surface(win, cr):
    cr.save(); cr.set_operator(cairo.OPERATOR_SOURCE)
    cr.set_source_rgba(0, 0, 0, 0); cr.paint()
    cr.set_operator(cairo.OPERATOR_OVER)
    w, h = win.get_allocated_width(), win.get_allocated_height()
    context = win.get_style_context()
    Gtk.render_background(context, cr, 0, 0, w, h)
    # Keep decoration inside the rounded card and behind all interactive content.
    r = 28
    cr.new_sub_path()
    for x,y,a in [(w-r,r,-math.pi/2),(w-r,h-r,0),(r,h-r,math.pi/2),(r,r,math.pi)]:
        cr.arc(x,y,r,a,a+math.pi/2)
    cr.close_path(); cr.clip()
    cr.set_source_rgba(0.85,0.85,0.85,0.045)
    flower(cr,w-34,85,108,6,0.3)
    cr.set_source_rgba(0.85,0.85,0.85,0.035)
    flower(cr,28,h-24,80,4,0.6)
    cr.set_source_rgba(0.85,0.85,0.85,0.06)
    cr.arc(w-115,h-35,9,0,math.tau);cr.fill()
    cr.restore()
    Gtk.render_frame(context,cr,0,0,w,h)
    return False
