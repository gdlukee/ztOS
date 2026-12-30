#!/usr/bin/python3
"""Once touched, goes in and out of its text field all the time."""
import sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
GLib.set_prgname(sys.argv[1])


def start(app):
    win = Gtk.ApplicationWindow(application=app, decorated=False)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    button, entry = Gtk.Button(label="touch", vexpand=True), Gtk.Entry(height_request=44)
    turn = [0]

    def flip():
        turn[0] += 1
        (entry if turn[0] % 2 else button).grab_focus()
        return True
    button.connect("clicked", lambda *_: GLib.timeout_add(4, flip))
    box.append(button); box.append(entry)
    win.set_child(box); win.present(); button.grab_focus()


app = Gtk.Application(application_id=sys.argv[1])
app.connect("activate", start)
app.run([])
