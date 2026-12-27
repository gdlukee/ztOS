"""Runs inside power-menu.sh's box (APPS="notifyd/ztnotifyd tests/tray-app.py"):
whose sound a notification makes, the ringer and do not disturb quick actions,
apps in the background, and an app's second window."""
import os, shutil, signal, socket, subprocess, sys, time
OUT, HOME, RUN = "/tmp/out", "/tmp/home", "/tmp/run"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
CONFIG = f"{HOME}/.config/ztmetro/config"
open(CONFIG, "w").write("lock = off\ntheme = dark\nring_volume = 50\nquick = ringer quiet wifi none none none none settings\n")
open(f"{OUT}/bin/pw-play", "w").write('#!/bin/sh\necho "$*" >> /tmp/out/played\n')
os.chmod(f"{OUT}/bin/pw-play", 0o755)
open(f"{HOME}/ding it's.wav", "wb").write(b"x" * 100)
sounds = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
sounds.bind(f"{RUN}/ztos-sounds.sock")
sounds.setblocking(False)
daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, text=True)
env = {**os.environ, "DBUS_SESSION_BUS_ADDRESS": daemon.stdout.readline().strip(), "GSK_RENDERER": "cairo", "GTK_A11Y": "none"}
os.environ.update(env)
log = open(f"{OUT}/log", "wb")
nd = subprocess.Popen(["ztnotifyd"], stdout=log, stderr=log, env=env)
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env=env)
from gi.repository import Gio, GLib
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
bad = 0


def tell(*lines):
    for line in lines:
        with open(f"{RUN}/ztmetro.ctl", "w") as f:
            f.write(line + "\n")
        time.sleep(.05)


def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True)
    bad |= not good


def picture(name):
    tell("screenshot"); time.sleep(1.2)
    d = f"{HOME}/Pictures/Screenshots"
    shutil.copy(max((f"{d}/{f}" for f in os.listdir(d)), key=os.path.getmtime), f"{OUT}/{name}.png")
    global banner
    banner = time.time()	# (the screenshot has one too)
    heard()


def heard():
    """The system sounds since the last look (5 is a notification's), and the files played."""
    got = []
    try:
        while True:
            got += sounds.recv(2)[:1]	# (an empty one only wakes the player)
    except BlockingIOError:
        pass
    f = f"{OUT}/played"
    files = open(f).read().split("\n")[:-1] if os.path.exists(f) else []
    if files:
        os.remove(f)
    return got.count(5), files


banner = 0
def note(title, app="Telegram Desktop", **hints):
    global banner
    heard()
    banner = time.time()
    v = {k.replace("_", "-"): GLib.Variant("b" if isinstance(x, bool) else "s", x) for k, x in hints.items()}
    bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
        GLib.Variant("(susssasa{sv}i)", (app, 0, "", title, "text", ["default", "Open"], v, -1)), None, 0, 3000)
    time.sleep(.7)
    return heard()


text = lambda: open(f"{OUT}/log", errors="replace").read()
shown = lambda: [l.split("'")[1] if "'" in l else "Start" for l in text().split("\n") if "] showing " in l][-1]
inhibited = lambda: open(f"{OUT}/inhibited").read()
def shade():
    time.sleep(max(0, banner + 5 - time.time()))	# (a banner covers the edge it is pulled from)
    tell("down 1 180 4"); [tell(f"move 1 180 {y}") for y in range(60, 700, 80)]; tell("up 1"); time.sleep(1)
def shut():
    tell("nav back"); time.sleep(1)
def tap(x, y, wait=1.0):
    tell(f"tap {x} {y}"); time.sleep(wait)


for _ in range(100):
    if os.path.exists(f"{RUN}/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(7)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.3)
caps = bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
    "GetCapabilities", None, None, 0, 3000).unpack()[0]
check(f"apps are told it can do sounds and be quiet {caps}", {"sound", "inhibitions"} <= set(caps))
tell("launch tray-app.py org.telegram.desktop"); time.sleep(3.5)
check("apps are told from the start", open(f"{RUN}/ztos-quiet").read() == "0\n")
check("the app is in front", shown() == "org.telegram.desktop")
check("ringer on: apps may make a sound", inhibited() == "0")
check("a plain notification: ztOS's sound, once", note("a") == (1, []))
s = note("b", sound_file=f"{HOME}/ding it's.wav")
check(f"one with its own sound: that one only {s}", s[0] == 0 and s[1] == [f"--volume 0.50 {HOME}/ding it's.wav"])
check("the next one: ztOS's again", note("c") == (1, []))
check("one that wants no sound: none", note("d", suppress_sound=True) == (0, []) and text().count("notification from Telegram Desktop") >= 4)
check("a file that is not there: ztOS's sound", note("e", sound_file="/nowhere.wav") == (1, []))
shade(); picture("shade-ringer")
tap(48, 78); picture("shade-vibrate")
check("ringer button: vibrate, apps told", inhibited() == "1" and "ring_volume = 0" in open(CONFIG).read())
shut()
check("on vibrate: silent, whoever's sound", note("f", sound_file=f"{HOME}/ding it's.wav") == (0, []) and note("g") == (0, []))
shade(); tap(48, 78)
check("ringer button again: back as it was", inhibited() == "0" and "ring_volume = 50" in open(CONFIG).read())
tap(135, 78); picture("shade-dnd")
check("do not disturb: apps told, remembered", inhibited() == "1" and "do_not_disturb = 1" in open(CONFIG).read())
shut()
check("do not disturb: silent", note("while quiet") == (0, []))
picture("dnd-no-banner")
shade(); tap(135, 78)
check("off again", inhibited() == "0" and note("h") == (1, []))
shut()
pid = int(subprocess.check_output(["pgrep", "-f", "tray-app.py org.telegram"], text=True).split()[0])
os.kill(pid, signal.SIGUSR1); time.sleep(1.5)
picture("second-window")
tap(180, 400, 1.5)
check("a second window shut: back in the app, not Start", shown() == "org.telegram.desktop")
tap(180, 720)
check("on Start", shown() == "Start")
shade()
tap(60, 188)	# CLEAR ALL
picture("tray")
check("listed as in the background", "in the background: Chat App" in text())
tap(150, 278, 1.5)
check("tapped: its window", shown() == "org.telegram.desktop")
tell("nav back"); time.sleep(1)
tap(180, 720); shade(); tap(338, 278, 1.5)
gone = subprocess.run(["pgrep", "-f", "tray-app.py org.telegram"], capture_output=True).returncode == 1
picture("tray-gone")
check("its cross: the app has quit", gone)
check("both still running", p.poll() is None and nd.poll() is None)
p.terminate(); nd.terminate(); daemon.terminate()
sys.exit(bad)
