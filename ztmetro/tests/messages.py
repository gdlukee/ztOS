"""Runs inside box.sh's box (APPS=tests/menu-app.py): a notification lights a dark
screen for a moment, and a menu stays on the screen."""
import os, signal, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
CONFIG = "lock = off\ntheme = dark\n"
open(f"{HOME}/.config/ztmetro/config", "w").write(CONFIG)
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "GSK_RENDERER": "cairo", "GTK_A11Y": "none"})
bad = 0
text = lambda: open(f"{OUT}/log", errors="replace").read()
lit = lambda: text().rfind("] screen on") > text().rfind("] screen off")


def tell(line):
    with open("/tmp/run/ztmetro.ctl", "w") as f:
        f.write(line + "\n")
    time.sleep(.05)


def quiet(word):
    open(f"{HOME}/.config/ztmetro/config", "w").write(CONFIG + f"do_not_disturb = {word}\n")
    p.send_signal(signal.SIGHUP); time.sleep(1)


def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True)
    bad |= not good


for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("screen off"); time.sleep(1.5)
check("the screen is off", "] screen off" in text() and not lit())
tell("notify Mail|someone|hello"); time.sleep(1.5)
check("an app's notification lights it", lit())
time.sleep(9)
check("then off again", not lit())
tell("notify Messaging|someone|hello"); time.sleep(1.5)
check("a text lights it too", lit())
time.sleep(5)
check("still lit after 6 seconds", lit())
time.sleep(4)
check("and off again by itself", not lit())
tell("notify Messaging|someone|hello"); time.sleep(1.5)
tell("down 1 180 400"); tell("up 1"); time.sleep(10)
check("touched meanwhile: it stays on as usual", lit())
quiet("on"); tell("screen off"); time.sleep(1.5); tell("notify Messaging|someone|hello"); time.sleep(1.5)
check("do not disturb: it stays off", not lit())
quiet("off"); tell("screen on"); time.sleep(1)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
tell("launch python3 /tmp/out/bin/menu-app.py"); time.sleep(6)
x, w, room = map(int, open(f"{OUT}/menu").read().split()) if os.path.exists(f"{OUT}/menu") else (0, 0, 0)
check(f"a menu at the edge stays on the screen (from {x} to {x + w} of {room})", w > 0 and x >= 0 and x + w <= room + 12)	# (its shadow may go over)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
