#!/usr/bin/env python3
"""Homelet Settings: a standalone window for the running desktop."""
import os
from pathlib import Path
import subprocess
import sys
import threading
import types
import settings_backend as backend

HERE=Path(__file__).resolve().parent


def install_launcher():
    root=Path(os.getenv('XDG_DATA_HOME',Path.home()/'.local/share'))/'applications'
    script=str(backend.CONFIG/'hypr/material/settings.py')
    quoted=script.replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$')
    backend.atomic(root/'homelet-settings.desktop',('[Desktop Entry]\nType=Application\nName=Homelet Settings\nComment=Personalize your desktop, displays and widgets\nExec=python3 "'+quoted+'"\nIcon=preferences-desktop\nTerminal=false\nCategories=Settings;DesktopSettings;\nStartupWMClass=local.homelet.Settings\n').encode())

if '--install-launcher' in sys.argv:
    install_launcher();raise SystemExit

import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('GdkPixbuf','2.0')
from gi.repository import Gtk,Gdk,Gio,GLib,GdkPixbuf
import widgets as widget
import palettes
import wallpaper_library as wallpapers


class Settings(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='local.homelet.Settings',flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window=None;self.busy=False;self.page='appearance';self.css=Gtk.CssProvider()
        self.connect('activate',self.activate_window)

    def style(self):
        colors=palettes.PALETTES[palettes.selected()]
        self.css.load_from_data((palettes.css(palettes.selected())+(HERE/'settings.css').read_text()).encode())
        self.colors=colors

    def activate_window(self,*_):
        if self.window:self.window.present();return
        install_launcher();widget.font_setup();self.style()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win=Gtk.ApplicationWindow(application=self,title='Homelet Settings');self.window=win
        win.set_default_size(980,740);win.set_size_request(640,450)
        header=Gtk.HeaderBar(title='Homelet',subtitle='Settings');header.set_show_close_button(True);win.set_titlebar(header)
        win.connect('destroy',lambda *_:setattr(self,'window',None))
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);win.add(outer)
        body=Gtk.Box(spacing=0);outer.pack_start(body,True,True,0);self.body=body
        sidebar=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);sidebar.set_border_width(18);sidebar.set_size_request(180,-1);sidebar.get_style_context().add_class('sidebar');body.pack_start(sidebar,False,False,0)
        brand=Gtk.Label(label='MAKE IT YOURS',xalign=0);brand.get_style_context().add_class('eyebrow');sidebar.pack_start(brand,False,False,16)
        self.navigation={}
        for key,label in [('appearance','Appearance'),('displays','Displays'),('widgets','Widgets'),('waybar','Waybar'),('about','About')]:
            button=Gtk.Button(label=label);button.set_halign(Gtk.Align.FILL);button.connect('clicked',lambda _,page=key:self.show_page(page));sidebar.pack_start(button,False,False,0);self.navigation[key]=button
        scroller=Gtk.ScrolledWindow();scroller.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);body.pack_start(scroller,True,True,0)
        self.content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16);self.content.set_border_width(28);scroller.add(self.content)
        self.status=Gtk.Label(label='Changes apply to your current session.',xalign=0);self.status.set_line_wrap(True);self.status.set_margin_start(24);self.status.set_margin_end(24);self.status.set_margin_top(12);self.status.set_margin_bottom(12);outer.pack_start(self.status,False,False,0)
        self.show_page(self.page);win.show_all();win.present()

    def label(self,text,style=None):
        label=Gtk.Label(label=text,xalign=0);label.set_line_wrap(True)
        if style:label.get_style_context().add_class(style)
        return label

    def card(self):
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);box.set_border_width(18);box.get_style_context().add_class('settings-card');return box

    def button(self,label,callback):
        button=Gtk.Button(label=label);button.connect('clicked',callback);return button

    def show_page(self,key):
        if self.busy:return
        self.page=key
        for name,button in self.navigation.items():
            context=button.get_style_context()
            (context.add_class if name==key else context.remove_class)('selected')
        for child in self.content.get_children():child.destroy()
        try:getattr(self,'page_'+key)()
        except Exception as error:self.content.pack_start(self.label(str(error),'muted'),False,False,0)
        self.content.show_all()

    def heading(self,title,description):
        self.content.pack_start(self.label(title,'page-title'),False,False,0)
        self.content.pack_start(self.label(description,'muted'),False,False,0)

    def work(self,task,message,done=None):
        if self.busy:return
        self.busy=True;self.hold();self.body.set_sensitive(False);self.status.set_text('Applying…')
        def finish(result,error):
            self.busy=False
            if self.window:
                self.body.set_sensitive(True)
                if error:self.status.set_text('Could not apply: '+error);self.show_page(self.page)
                else:
                    self.style();self.status.set_text(message)
                    if done:done(result)
                    else:self.show_page(self.page)
            self.release();return False
        def run():
            try:result=task();error=None
            except Exception as exc:result=None;error=str(exc)
            GLib.idle_add(finish,result,error)
        threading.Thread(target=run,daemon=True).start()

    def launch(self,script,*args):
        subprocess.Popen([sys.executable,str(script),*args],start_new_session=True)

    def page_appearance(self):
        self.heading('A little more you.','Choose a palette, then give your wallpaper the same colors.')
        preview=self.card();path=wallpapers.STATE/'current.png'
        if not path.exists():path=wallpapers.DEFAULT
        try:
            pixbuf=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),1400,900,True)
            art=Gtk.DrawingArea();art.set_size_request(-1,180)
            def draw_wallpaper(area,cr):
                width,height=area.get_allocated_width(),area.get_allocated_height()
                factor=max(width/pixbuf.get_width(),height/pixbuf.get_height())
                widget.rounded(cr,0,0,width,height,18);cr.clip()
                cr.translate((width-pixbuf.get_width()*factor)/2,(height-pixbuf.get_height()*factor)/2)
                cr.scale(factor,factor);Gdk.cairo_set_source_pixbuf(cr,pixbuf,0,0);cr.paint();return False
            art.connect('draw',draw_wallpaper);preview.pack_start(art,False,False,0)
        except GLib.Error:pass
        self.content.pack_start(preview,False,False,0)
        grid=Gtk.Grid(column_spacing=12,row_spacing=12);self.content.pack_start(grid,False,False,0)
        for i,(name,colors) in enumerate(palettes.PALETTES.items()):
            button=Gtk.Button();box=Gtk.Box(spacing=8);box.set_border_width(10);button.add(box)
            swatch=Gtk.DrawingArea();swatch.set_size_request(32,32)
            def draw(area,cr,color=colors[3]):widget.color(cr,color);widget.flower(cr,16,16,15,6);return False
            swatch.connect('draw',draw);box.pack_start(swatch,False,False,0)
            box.pack_start(Gtk.Label(label=colors[0]+(' ✓' if name==palettes.selected() else '')),True,True,0)
            button.connect('clicked',lambda _,key=name:self.work(lambda:palettes.apply(key),'Color scheme applied.'))
            button.set_hexpand(True);grid.attach(button,i%2,i//2,1,1)
        card=self.card();self.content.pack_start(card,False,False,0)
        card.pack_start(self.label('Wallpaper colors','card-title'),False,False,0)
        effect=Gtk.ComboBoxText()
        for key,label in wallpapers.EFFECTS.items():effect.append(key,label)
        effect.set_active_id(wallpapers.read_settings()['effect'])
        def change_effect(combo):
            key=combo.get_active_id();self.work(lambda:wallpapers.refresh_effect(key),'Wallpaper colors applied.')
        effect.connect('changed',change_effect)
        card.pack_start(effect,False,False,0)
        card.pack_start(self.button('Browse wallpapers',lambda *_:self.launch(HERE/'wallpaper_picker.py')),False,False,0)

    def page_displays(self):
        self.heading('Comfort at every size.','Change scale per display. Resolution, refresh rate and placement stay with your monitor rules.')
        self.content.pack_start(self.button('Refresh displays',lambda *_:self.show_page('displays')),False,False,0)
        for monitor in backend.monitors():
            card=self.card();self.content.pack_start(card,False,False,0)
            card.pack_start(self.label(monitor['name'],'card-title'),False,False,0)
            card.pack_start(self.label(f"{monitor['width']} × {monitor['height']} · {monitor['refreshRate']:.0f} Hz · current scale {monitor['scale']:g}",'muted'),False,False,0)
            row=Gtk.Box(spacing=12);card.pack_start(row,False,False,0)
            scale=Gtk.SpinButton.new_with_range(.75,3,.05);scale.set_digits(2);scale.set_value(monitor['scale']);row.pack_start(scale,True,True,0)
            def apply(_,name=monitor['name'],control=scale):
                value=control.get_value()
                self.work(lambda:backend.set_scale(name,value),f'{name}: scale {value:g} saved.')
            row.pack_start(self.button('Apply scale',apply),False,False,0)

    def page_widgets(self):
        self.heading('Build your own space.','Choose a widget, place it on a screen, then Save in the editor.')
        row=Gtk.Box(spacing=10);self.content.pack_start(row,False,False,0)
        target=Gtk.ComboBoxText();target.append('edit','Desktop');target.append('lock-edit','Lock screen');target.set_active(0);row.pack_start(target,True,True,0)
        row.pack_start(self.button('Open editor',lambda *_:self.launch(HERE/'widgets.py',target.get_active_id())),False,False,0)
        flow=Gtk.FlowBox();flow.set_selection_mode(Gtk.SelectionMode.NONE);flow.set_min_children_per_line(2);flow.set_max_children_per_line(3);flow.set_row_spacing(12);flow.set_column_spacing(12);self.content.pack_start(flow,False,False,0)
        preview=types.SimpleNamespace(colors=self.colors,weather_data={},weather_offline=False,metric_data={},metric_fraction=lambda _:None,audio=types.SimpleNamespace(values=[0]*24,error=None))
        for kind,(label,bw,bh) in widget.layouts.SPECS.items():
            card=self.card();card.set_size_request(170,-1)
            area=Gtk.DrawingArea();area.set_size_request(140,106)
            def draw(area,cr,key=kind,w=bw,h=bh):
                scale=min(area.get_allocated_width()/w,100/h)
                cr.translate((area.get_allocated_width()-w*scale)/2,3);cr.scale(scale,scale)
                painter=object.__new__(widget.Surface);painter.app=preview;painter.draw_item(cr,w,h,{'kind':key,'id':'settings-preview'});return False
            area.connect('draw',draw);card.pack_start(area,False,False,0);card.pack_start(self.label(label,'card-title'),False,False,0)
            card.pack_start(self.button('Place widget',lambda _,key=kind:self.launch(HERE/'widgets.py',target.get_active_id(),key)),False,False,0);flow.add(card)

    def page_waybar(self):
        self.heading('Your panel, your essentials.','Show, hide and reorder modules. Changes apply immediately; module actions and personal settings are preserved.')
        data=backend.read_bar()
        for section,title in backend.SECTIONS.items():
            card=self.card();self.content.pack_start(card,False,False,0);card.pack_start(self.label(title,'card-title'),False,False,0)
            enabled=backend.module_list(data,section)
            for name in backend.candidates(data,section):
                row=Gtk.Box(spacing=8);card.pack_start(row,False,False,0)
                label=backend.LABELS.get(name,name.replace('custom/ws','Workspace '));row.pack_start(self.label(label),True,True,0)
                if name in enabled:
                    for caption,step in [('↑',-1),('↓',1)]:
                        b=self.button(caption,lambda _,s=section,n=name,d=step:self.work(lambda:backend.edit_module(s,n,direction=d),'Panel order updated.'));row.pack_start(b,False,False,0)
                switch=Gtk.Switch();switch.set_active(name in enabled)
                def toggle(control,param,s=section,n=name):
                    value=control.get_active();self.work(lambda:backend.edit_module(s,n,value),'Panel updated.')
                switch.connect('notify::active',toggle);row.pack_start(switch,False,False,0)

    def page_about(self):
        self.heading('Homelet','A personal Material-inspired environment, from the desktop to your watch.')
        card=self.card();self.content.pack_start(card,False,False,0)
        for text in ['Settings changes apply to the current session and persist across login.',
                     'Super + I opens Settings. Super + W opens wallpapers.',
                     'Desktop and lock screen layouts are saved separately.',
                     'Waybar changes are backed up in ~/.local/state/homelet/settings-backups.']:
            card.pack_start(self.label(text,'muted'),False,False,0)

if __name__=='__main__':raise SystemExit(Settings().run(sys.argv))
