#!/usr/bin/python3
"""A stand-in for an app like Telegram: closed, it runs on with an icon in the
tray (org.kde.StatusNotifierItem); it asks before making its own sound
("Inhibited"). SIGUSR1 opens a second window of it, SIGUSR2 quits it."""
import signal, sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
GLib.set_prgname(sys.argv[1])
OUT = "/tmp/out"
XML = """<node><interface name='org.kde.StatusNotifierItem'>
<property name='Id' type='s' access='read'/><property name='Title' type='s' access='read'/>
<method name='Activate'><arg type='i' direction='in'/><arg type='i' direction='in'/></method></interface></node>"""
bus = Gio.bus_get_sync(Gio.BusType.SESSION)


def called(conn, sender, path, iface, method, args, inv):
    open(f"{OUT}/activated", "a").write("x")
    inv.return_value(None)
    win.present()


bus.register_object("/StatusNotifierItem", Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], called,
    lambda c, s, p, i, name: GLib.Variant("s", {"Id": "TelegramDesktop", "Title": "Chat App"}[name]), None)
bus.call_sync("org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", "org.kde.StatusNotifierWatcher",
    "RegisterStatusNotifierItem", GLib.Variant("(s)", (bus.get_unique_name(),)), None, 0, 3000)


def quiet(*_):
    v = bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.DBus.Properties",
        "Get", GLib.Variant("(ss)", ("org.freedesktop.Notifications", "Inhibited")), None, 0, 3000)
    open(f"{OUT}/inhibited", "w").write(str(int(v.unpack()[0])))


bus.signal_subscribe("org.freedesktop.Notifications", "org.freedesktop.DBus.Properties", "PropertiesChanged",
    "/org/freedesktop/Notifications", None, 0, quiet)
quiet()


def start(app):
    global win
    win = Gtk.ApplicationWindow(application=app, decorated=False, hide_on_close=True)
    win.set_child(Gtk.Label(label="CHAT APP"))
    win.present()


def second(*_):
    w = Gtk.Window(application=app, decorated=False, title="picture")
    b = Gtk.Button(label="A PICTURE")
    b.connect("clicked", lambda *_: w.close())
    w.set_child(b)
    w.present()
    return True


app = Gtk.Application(application_id=sys.argv[1], flags=Gio.ApplicationFlags.NON_UNIQUE)
app.connect("activate", start)
app.hold()
GLib.unix_signal_add(0, signal.SIGUSR1, second)
GLib.unix_signal_add(0, signal.SIGUSR2, lambda *_: app.quit())
app.run([])
