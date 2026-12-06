"""On-demand Linux metrics; no background collector or process command lines."""
from collections import deque
from pathlib import Path
import os
import shutil
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, GLib


def cpu_snapshot(text):
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if parts and (parts[0] == 'cpu' or parts[0][3:].isdigit() and parts[0].startswith('cpu')):
            values = list(map(int, parts[1:9]))  # guest time already counted in user/nice
            result[parts[0]] = (sum(values), values[3] + (values[4] if len(values)>4 else 0))
    return result


def cpu_usage(before, after):
    result = {}
    for name,(total,idle) in after.items():
        previous = before.get(name, (total,idle)); delta = total-previous[0]
        result[name] = max(0,min(100,100*(1-(idle-previous[1])/delta))) if delta>0 else 0
    return result


def memory_info(text):
    rows = {line.split(':')[0]: int(line.split()[1])*1024 for line in text.splitlines() if ':' in line}
    total=rows['MemTotal']; available=rows.get('MemAvailable',rows.get('MemFree',0))
    return total, total-available, rows.get('SwapTotal',0), rows.get('SwapTotal',0)-rows.get('SwapFree',0)


def add_stats(box, window, focus='cpu'):
    history = deque(maxlen=60)
    header = Gtk.Box(spacing=18)
    labels = []
    for name in ('CPU','Memory'):
        card=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4);card.get_style_context().add_class('metric-card')
        card.pack_start(Gtk.Label(label=name),False,False,0)
        value=Gtk.Label(label='…');value.get_style_context().add_class('metric-value');card.pack_start(value,False,False,0)
        labels.append(value);header.pack_start(card,True,True,0)
    box.pack_start(header,False,False,0)
    chart=Gtk.DrawingArea();chart.set_size_request(380,94)
    def draw(widget,cr):
        w,h=widget.get_allocated_width(),widget.get_allocated_height()
        color=widget.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        cr.set_source_rgba(color.red,color.green,color.blue,.13);cr.set_line_width(1)
        for level in (0,25,50,75,100):
            y=h-8-(h-16)*level/100;cr.move_to(0,y);cr.line_to(w,y)
        cr.stroke();cr.set_source_rgba(color.red,color.green,color.blue,.9);cr.set_line_width(2)
        for i,value in enumerate(history):
            x=w*(i+60-len(history))/59;y=h-8-(h-16)*value/100
            if i:cr.line_to(x,y)
            else:cr.move_to(x,y)
        cr.stroke();return False
    chart.connect('draw',draw);box.pack_start(chart,False,False,0)
    caption=Gtk.Label(label=('Memory' if focus=='memory' else 'CPU')+' · last 60 seconds',xalign=0);caption.get_style_context().add_class('muted');box.pack_start(caption,False,False,0)
    grid=Gtk.Grid(column_spacing=8,row_spacing=6);box.pack_start(grid,False,False,0)
    bars={};before=[cpu_snapshot(Path('/proc/stat').read_text())]
    for i,name in enumerate(k for k in before[0] if k!='cpu'):
        bar=Gtk.ProgressBar();bar.get_style_context().add_class('corebar');bar.set_show_text(True);bar.set_text(name.replace('cpu',''));bar.set_size_request(42,-1)
        grid.attach(bar,i%8,i//8,1,1);bars[name]=bar
    details=Gtk.Label(xalign=0);details.get_style_context().add_class('muted');box.pack_start(details,False,False,0)
    def update():
        try:
            after=cpu_snapshot(Path('/proc/stat').read_text());usage=cpu_usage(before[0],after);before[0]=after
            total,used,swap,swapused=memory_info(Path('/proc/meminfo').read_text())
            percent=used/total*100;labels[0].set_text(f'{usage.get("cpu",0):.0f}%');labels[1].set_text(f'{used/2**30:.1f} GiB')
            history.append(percent if focus=='memory' else usage.get('cpu',0));chart.queue_draw()
            for name,bar in bars.items():bar.set_fraction(usage.get(name,0)/100);bar.set_tooltip_text(f'{name}: {usage.get(name,0):.0f}%')
            disk=shutil.disk_usage('/');up=int(float(Path('/proc/uptime').read_text().split()[0]))
            details.set_text(f'RAM {used/2**30:.1f} / {total/2**30:.1f} GiB · {percent:.0f}%\n'
                             f'Swap {swapused/2**30:.1f} / {swap/2**30:.1f} GiB\n'
                             f'Root disk {disk.used/2**30:.0f} / {disk.total/2**30:.0f} GiB\n'
                             f'Load {os.getloadavg()[0]:.2f} · Uptime {up//3600}h {up//60%60}m')
        except (OSError,ValueError,KeyError) as error:details.set_text(f'Metrics unavailable: {error}')
        return True
    # First CPU value needs two samples; no misleading zero before the first second.
    timer=GLib.timeout_add_seconds(1,update)
    window.connect('destroy',lambda *_:GLib.source_remove(timer))
