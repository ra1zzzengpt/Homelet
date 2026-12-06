#!/usr/bin/env python3
"""Desktop widgets and a per-monitor drag/resize editor using GTK layer-shell."""
import copy
import ctypes
import datetime as dt
import html
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid

import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('GtkLayerShell','0.1')
gi.require_foreign('cairo')
from gi.repository import Gtk, Gdk, Gio, GLib, GtkLayerShell as Layer
import cairo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'waybar'))
import palettes
import weather
from material_surface import flower, draw_surface
import widget_layout as layouts
from widget_audio import Spectrum
from wallpaper_library import STATE as WALLPAPER_STATE, DEFAULT as DEFAULT_WALLPAPER


def font_setup():
    # Register the bundled OFL numeric font for this process only.
    lib=ctypes.CDLL('libfontconfig.so.1')
    lib.FcConfigGetCurrent.restype=ctypes.c_void_p
    lib.FcConfigAppFontAddFile.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
    lib.FcConfigAppFontAddFile(lib.FcConfigGetCurrent(),os.fsencode(HERE/'homelet_bubble.ttf'))


def color(cr,value,alpha=1):
    cr.set_source_rgba(*(int(value[i:i+2],16)/255 for i in (1,3,5)),alpha)


def rounded(cr,x,y,w,h,r):
    r=min(r,w/2,h/2);cr.new_sub_path()
    for cx,cy,a in [(x+w-r,y+r,-math.pi/2),(x+w-r,y+h-r,0),(x+r,y+h-r,math.pi/2),(x+r,y+r,math.pi)]:
        cr.arc(cx,cy,r,a,a+math.pi/2)
    cr.close_path()


def text(cr,value,x,y,size,fill,family='Google Sans',center=False):
    cr.select_font_face(family,cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    if center:
        ext=cr.text_extents(value);x-=(ext.width/2+ext.x_bearing)
    color(cr,fill);cr.move_to(x,y);cr.show_text(value)


class Surface:
    def __init__(self,app,name,monitor,editing=False):
        self.app=app;self.name=name;self.monitor=monitor;self.editing=editing;self.selected=None;self.drag=None
        self.items=copy.deepcopy(app.layout.get(name,[])) if editing else app.layout.get(name,[])
        self.wallpaper=None
        if editing:
            for path in (WALLPAPER_STATE/'current.png',DEFAULT_WALLPAPER):
                try:self.wallpaper=cairo.ImageSurface.create_from_png(str(path));break
                except (OSError,cairo.Error):pass
        win=Gtk.Window(title='Homelet desktop editor' if editing else 'Homelet widgets');self.window=win
        win.set_decorated(False);win.set_app_paintable(True)
        visual=win.get_screen().get_rgba_visual()
        if visual:win.set_visual(visual)
        Layer.init_for_window(win);Layer.set_monitor(win,monitor)
        Layer.set_namespace(win,'homelet-widget-editor' if editing else 'homelet-desktop-widgets')
        Layer.set_layer(win,Layer.Layer.OVERLAY if editing else Layer.Layer.BOTTOM)
        Layer.set_keyboard_mode(win,Layer.KeyboardMode.EXCLUSIVE if editing else Layer.KeyboardMode.NONE)
        Layer.set_exclusive_zone(win,-1)
        for edge in (Layer.Edge.TOP,Layer.Edge.BOTTOM,Layer.Edge.LEFT,Layer.Edge.RIGHT):Layer.set_anchor(win,edge,True)
        overlay=Gtk.Overlay();win.add(overlay)
        area=Gtk.DrawingArea();self.area=area;overlay.add(area);area.connect('draw',self.draw)
        if editing:
            area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
            area.connect('button-press-event',self.press);area.connect('motion-notify-event',self.motion);area.connect('button-release-event',self.release)
            win.connect('key-press-event',self.key)
            toolbar=Gtk.Box(spacing=8);toolbar.set_halign(Gtk.Align.CENTER);toolbar.set_valign(Gtk.Align.START)
            toolbar.set_margin_top(58);toolbar.set_border_width(12);toolbar.get_style_context().add_class('editor-toolbar')
            overlay.add_overlay(toolbar)
            toolbar.pack_start(Gtk.Label(label=name),False,False,0)
            for label,callback in [('+ Weather',lambda *_:self.add('weather')),('+ Clock',lambda *_:self.add('clock')),
                                   ('+ Equalizer',lambda *_:self.add('visualizer')),('Remove',self.remove),
                                   ('Cancel',lambda *_:app.end_edit(False)),('Save',lambda *_:app.end_edit(True))]:
                b=Gtk.Button(label=label);b.connect('clicked',callback);toolbar.pack_start(b,False,False,0)
            hint=Gtk.Label(label='Drag to move · lower-right handle to resize · Delete to remove · Esc to cancel')
            hint.set_halign(Gtk.Align.CENTER);hint.set_valign(Gtk.Align.END);hint.set_margin_bottom(24)
            hint.get_style_context().add_class('editor-toolbar');overlay.add_overlay(hint)
        else:
            win.set_accept_focus(False)
            win.connect('realize',lambda w:w.get_window().input_shape_combine_region(cairo.Region(),0,0))
        win.show_all()

    def size(self):
        geometry=self.monitor.get_geometry()
        return geometry.width,geometry.height

    def rect(self,item):
        return tuple(item[k]*size for k,size in zip(('x','y','w','h'),self.size()*2))

    def add(self,kind):
        if len(self.items)>=32:return
        w,h=self.size()
        size={'clock':(260,300),'weather':(300,190),'visualizer':(360,170)}[kind]
        item=layouts.normalize({'id':uuid.uuid4().hex,'kind':kind,'x':.12+.025*len(self.items),'y':.2+.025*len(self.items),'w':size[0]/w,'h':size[1]/h})
        self.items.append(item);self.selected=item['id'];self.area.queue_draw();self.app.sync_data()

    def remove(self,*_):
        self.items[:]=[item for item in self.items if item['id']!=self.selected]
        self.selected=None;self.area.queue_draw();self.app.sync_data()

    def press(self,area,event):
        if event.button!=1:return False
        self.selected=None
        for item in reversed(self.items):
            x,y,w,h=self.rect(item)
            if x<=event.x<=x+w and y<=event.y<=y+h:
                self.selected=item['id'];self.drag=(item,event.x,event.y,dict(item),event.x>x+w-24 and event.y>y+h-24);break
        area.queue_draw();return True

    def motion(self,area,event):
        if not self.drag:return False
        item,sx,sy,old,resize=self.drag;w,h=area.get_allocated_width(),area.get_allocated_height()
        dx,dy=(event.x-sx)/w,(event.y-sy)/h
        if resize:
            item['w']=min(1-old['x'],max(120/w,old['w']+dx));item['h']=min(1-old['y'],max(100/h,old['h']+dy))
        else:
            item['x']=max(0,min(1-item['w'],old['x']+dx));item['y']=max(0,min(1-item['h'],old['y']+dy))
        area.queue_draw();return True

    def release(self,*_):self.drag=None;return True

    def key(self,win,event):
        if event.keyval==Gdk.KEY_Escape:self.app.end_edit(False);return True
        if event.keyval in (Gdk.KEY_Delete,Gdk.KEY_BackSpace):self.remove();return True
        return False

    def draw(self,area,cr):
        cr.set_operator(cairo.OPERATOR_SOURCE);cr.set_source_rgba(0,0,0,.4 if self.editing else 0);cr.paint();cr.set_operator(cairo.OPERATOR_OVER)
        if self.editing and self.wallpaper:
            width,height=self.size();factor=max(width/self.wallpaper.get_width(),height/self.wallpaper.get_height())
            cr.save();cr.translate((width-self.wallpaper.get_width()*factor)/2,(height-self.wallpaper.get_height()*factor)/2)
            cr.scale(factor,factor);cr.set_source_surface(self.wallpaper);cr.paint();cr.restore()
            cr.set_source_rgba(0,0,0,.2);cr.paint()
        for item in self.items:
            x,y,w,h=self.rect(item);cr.save();rounded(cr,x,y,w,h,28);cr.clip()
            color(cr,self.app.colors[1],.92);cr.paint()
            color(cr,self.app.colors[3],.05);flower(cr,x+w-20,y+25,min(w,h)*.65,6,.3)
            cr.translate(x,y)
            if item['kind']=='clock':self.draw_clock(cr,w,h)
            elif item['kind']=='weather':self.draw_weather(cr,w,h)
            else:self.draw_audio(cr,w,h)
            cr.restore()
            if self.editing and item['id']==self.selected:
                color(cr,self.app.colors[3]);cr.set_line_width(2);rounded(cr,x+1,y+1,w-2,h-2,28);cr.stroke()
                rounded(cr,x+w-19,y+h-19,15,15,5);cr.fill()
        return False

    def draw_clock(self,cr,w,h):
        now=dt.datetime.now();digits=now.strftime('%H%M');factor=min(w/260,(h-26)/280)
        cr.save();cr.translate((w-232*factor)/2,(h-256*factor)/2-9);cr.scale(factor,factor)
        for value,(x,y,angle),shade in zip(digits,[(0,0,7),(104,0,7),(0,106,0),(104,106,-7)],['#cbcbcb',self.app.colors[3],self.app.colors[4],'#999999']):
            cr.save();cr.translate(x+64,y+75);cr.rotate(math.radians(angle))
            cr.select_font_face('Homelet Bubble');cr.set_font_size(172)
            ext=cr.text_extents(value);cr.move_to(-ext.x_bearing-ext.width/2,-ext.y_bearing-ext.height/2)
            cr.text_path(value);color(cr,self.app.colors[1]);cr.set_line_width(6);cr.stroke_preserve();color(cr,shade);cr.fill();cr.restore()
        cr.restore();text(cr,now.strftime('%a, %d %b'),w/2,h-15,12,self.app.colors[5],center=True)

    def draw_weather(self,cr,w,h):
        cr.save();cr.scale(w/300,h/190)
        color(cr,self.app.colors[3],.25);flower(cr,245,70,38,8)
        text(cr,self.app.weather_text,22,92,47,self.app.colors[4])
        lines=self.app.weather_detail.splitlines()
        text(cr,(lines[0] if lines else 'Weather')[:32],22,130,14,self.app.colors[3])
        text(cr,(lines[1] if len(lines)>1 else 'Waiting for data')[:49],22,152,10,self.app.colors[5])
        text(cr,'Open-Meteo'+(' · offline' if self.app.weather_offline else ''),22,175,10,self.app.colors[5]);cr.restore()

    def draw_audio(self,cr,w,h):
        text(cr,'Equalizer',18,28,13,self.app.colors[5])
        step=(w-36)/24
        for i,value in enumerate(self.app.audio.values):
            height=max(4,(h-67)*value/100)
            color(cr,self.app.colors[3],.4+.6*value/100)
            rounded(cr,18+i*step,h-20-height,max(2,step-4),height,5);cr.fill()
        if self.app.audio.error:text(cr,self.app.audio.error[:48],18,h/2,11,self.app.colors[5])


class Widgets(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='local.homelet.DesktopWidgets',flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.views={};self.editor=None;self.chooser=None;self.layout={};self.monitors={}
        self.weather_text='—°';self.weather_detail='Weather\nLoading…';self.weather_offline=False;self.fetching=False;self.weather_updated=0
        self.colors=palettes.PALETTES[palettes.selected()]
        self.audio=Spectrum(self.redraw_audio);self.minute=None
        self.connect('startup',self.start);self.connect('command-line',self.command);self.connect('shutdown',self.shutdown)

    def start(self,*_):
        self.hold();font_setup();self.layout=layouts.load();self.display=Gdk.Display.get_default()
        self.css=Gtk.CssProvider();self.refresh_style()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.refresh_monitors()
        self.display.connect('monitor-added',lambda *_:GLib.timeout_add(300,self.refresh_monitors))
        self.display.connect('monitor-removed',lambda *_:GLib.timeout_add(300,self.refresh_monitors))
        layouts.STATE.parent.mkdir(parents=True,exist_ok=True)
        self.watcher=Gio.File.new_for_path(str(layouts.STATE.parent)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
        self.watcher.connect('changed',self.changed)
        self.timer=GLib.timeout_add_seconds(5,self.tick)
        self.clock_timer=GLib.timeout_add(max(1,int((60-time.time()%60)*1000)),self.clock_tick)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:self.quit() or False)

    def refresh_style(self):
        folder=HERE.parents[1]/'waybar'
        self.css.load_from_data((folder/'popups.css').read_bytes()+b'\n'+(folder/'colors.css').read_bytes()+b'\n.editor-toolbar { background: @surface; border-radius: 18px; padding: 12px; }')

    def command(self,app,invocation):
        args=invocation.get_arguments()[1:]
        if '--quit' in args:self.quit()
        elif 'edit' in args:self.choose_monitor()
        return 0

    def refresh_monitors(self):
        try:rows=json.loads(subprocess.check_output(['hyprctl','monitors','-j'],text=True,timeout=3))
        except (OSError,ValueError,subprocess.SubprocessError):rows=[]
        monitors={}
        for i in range(self.display.get_n_monitors()):
            monitor=self.display.get_monitor(i);g=monitor.get_geometry()
            row=next((r for r in rows if r.get('x')==g.x and r.get('y')==g.y),None)
            name=row['name'] if row else f'{monitor.get_model() or "Display"}-{i}'
            monitors[name]=monitor
        self.monitors=monitors
        if self.editor and self.editor.name not in monitors:self.end_edit(False)
        self.rebuild();return False

    def rebuild(self):
        for view in self.views.values():view.window.destroy()
        self.views={}
        for name,monitor in self.monitors.items():
            if self.layout.get(name) and not (self.editor and self.editor.name==name):self.views[name]=Surface(self,name,monitor)
        self.sync_data()

    def changed(self,watcher,file,other,event):
        if file.get_basename()=='widgets.json' and not self.editor:
            self.layout=layouts.load();self.rebuild()
        elif file.get_basename()=='palette.json':
            self.colors=palettes.PALETTES[palettes.selected()];self.refresh_style();self.redraw()

    def choose_monitor(self):
        if self.editor:self.editor.window.present();return
        if self.chooser:self.chooser.present();return
        win=Gtk.ApplicationWindow(application=self,title='Widget displays');self.chooser=win
        win.set_decorated(False);win.set_app_paintable(True)
        visual=win.get_screen().get_rgba_visual()
        if visual:win.set_visual(visual)
        win.connect('draw',draw_surface)
        Layer.init_for_window(win);Layer.set_namespace(win,'minimal-popup')
        Layer.set_layer(win,Layer.Layer.OVERLAY);Layer.set_keyboard_mode(win,Layer.KeyboardMode.EXCLUSIVE)
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);box.set_border_width(22);win.add(box)
        box.pack_start(Gtk.Label(label='Choose a screen to edit'),False,False,0)
        for name,monitor in self.monitors.items():
            g=monitor.get_geometry();b=Gtk.Button(label=f'{name} · {g.width} × {g.height}')
            b.connect('clicked',lambda _,key=name:self.begin_edit(key));box.pack_start(b,False,False,0)
        cancel=Gtk.Button(label='Cancel');cancel.connect('clicked',lambda *_:win.destroy());box.pack_start(cancel,False,False,0)
        win.connect('destroy',lambda *_:setattr(self,'chooser',None))
        win.connect('key-press-event',lambda w,e:w.destroy() if e.keyval==Gdk.KEY_Escape else False)
        win.show_all()

    def begin_edit(self,name):
        if self.chooser:self.chooser.destroy()
        if name not in self.monitors:return
        if name in self.views:self.views.pop(name).window.destroy()
        self.editor=Surface(self,name,self.monitors[name],True);self.sync_data()

    def end_edit(self,save):
        if not self.editor:return
        if save:
            try:layouts.save_monitor(self.editor.name,self.editor.items)
            except OSError as exc:
                dialog=Gtk.MessageDialog(transient_for=self.editor.window,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text='Could not save widgets',secondary_text=str(exc));dialog.run();dialog.destroy();return
        self.editor.window.destroy();self.editor=None;self.layout=layouts.load();self.rebuild()

    def all_items(self):
        return [item for view in [*self.views.values(),*([self.editor] if self.editor else [])] for item in view.items]

    def sync_data(self):
        kinds={i['kind'] for i in self.all_items()}
        self.audio.sync('visualizer' in kinds)
        if 'weather' in kinds and not self.fetching and time.time()-self.weather_updated>600:
            self.fetching=True
            def fetch():
                try:result=weather.weather();error=False
                except (OSError,ValueError,KeyError,TypeError):result=None;error=True
                GLib.idle_add(self.got_weather,result,error)
            threading.Thread(target=fetch,daemon=True).start()

    def got_weather(self,result,error):
        self.fetching=False;self.weather_updated=time.time();self.weather_offline=error
        if result:self.weather_text=result['text'];self.weather_detail=html.unescape(result['tooltip'])
        elif self.weather_text=='—°':self.weather_detail='Weather unavailable\nCheck network and weather location'
        self.redraw();return False

    def redraw(self):
        for view in [*self.views.values(),*([self.editor] if self.editor else [])]:view.area.queue_draw()

    def redraw_audio(self):
        for view in [*self.views.values(),*([self.editor] if self.editor else [])]:
            if any(i['kind']=='visualizer' for i in view.items):view.area.queue_draw()

    def clock_tick(self):
        self.redraw()
        self.clock_timer=GLib.timeout_add(max(1,int((60-time.time()%60)*1000)),self.clock_tick)
        return False

    def tick(self):
        self.sync_data();return True

    def shutdown(self,*_):
        self.audio.stop()
        if hasattr(self,'timer'):GLib.source_remove(self.timer)
        if hasattr(self,'clock_timer'):GLib.source_remove(self.clock_timer)
        for view in self.views.values():view.window.destroy()
        if self.editor:self.editor.window.destroy()

if __name__=='__main__':
    raise SystemExit(Widgets().run(sys.argv))
