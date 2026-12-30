#!/usr/bin/python3
"""An app with a menu that opens at its right edge, too wide for the room there.
Says where the menu is in OUT/menu: its x, its width, the window's width."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk
GLib.set_prgname("org.menu.app")


def start(app):
    win = Gtk.ApplicationWindow(application=app, decorated=False)
    room = Gtk.Box()
    win.set_child(room)
    menu = Gtk.Popover(has_arrow=False, halign=Gtk.Align.START, autohide=False)
    menu.set_child(Gtk.Label(label="a menu entry that is rather wide", width_request=200, height_request=200))
    menu.set_parent(room)
    win.present()

    def show():
        spot = Gdk.Rectangle()
        spot.x, spot.y, spot.width, spot.height = win.get_width() - 20, 300, 1, 1
        menu.set_pointing_to(spot)
        menu.popup()

    def say():
        s = menu.get_surface() if menu.get_mapped() else None
        if s:
            open("/tmp/out/menu", "w").write(f"{s.get_position_x()} {s.get_width()} {win.get_width()}")
        return True

    GLib.timeout_add(1500, lambda: show())
    GLib.timeout_add(200, say)


app = Gtk.Application(application_id="org.menu.app")
app.connect("activate", start)
app.run([])
