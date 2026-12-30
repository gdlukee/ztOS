"""Runs inside power-menu.sh's box (APPS=chat-app.py): an app that isn't ztOS's
own gets the room above the keyboard, and opening a chat in Telegram does not
bring the keyboard up; tapping the message box does."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "GSK_RENDERER": "cairo", "GTK_A11Y": "none"})
bad = 0


def tell(*lines):
    for line in lines:
        with open("/tmp/run/ztmetro.ctl", "w") as f:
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


text = lambda: open(f"{OUT}/log", errors="replace").read()
up = lambda: text().rfind("keyboard shown") > text().rfind("keyboard hidden")
ident = ""
height = lambda: int(open(f"{OUT}/height-{ident}").read() or 0)


def app(name, floor=0):
    global ident
    ident = name
    tell(f"launch env FLOOR={floor} python3 /tmp/out/bin/chat-app.py {ident}")
    for _ in range(100):
        if f"showing app '{ident}'" in text(): break
        time.sleep(.1)
    time.sleep(1.5)


for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
app("org.telegram.desktop")
full = height()
check(f"the whole room without the keyboard ({full})", full > 600)
tell("tap 180 130"); time.sleep(1.2)
check("Telegram: a chat opened, no keyboard", not up() and height() == full)
tell("tap 180 400"); time.sleep(1.2)
check("a tap among the messages: none either", not up())
tell("tap 180 668"); time.sleep(1.5)
check(f"a tap at the message box: the keyboard, and less room ({height()})", up() and height() < full - 150)
picture("telegram")
tell("tap 180 500"); time.sleep(.8)
check("it can be typed into", os.path.exists(f"{OUT}/typed") and len(open(f"{OUT}/typed").read()) > 0)
tell("nav search"); time.sleep(1.2)
check("put away by hand: gone, and the whole room again", not up() and height() == full)
tell("tap 180 400"); time.sleep(1)
check("a tap among the messages: it stays away", not up())
tell("tap 180 668"); time.sleep(1.5)
check("a tap at the message box: back", up() and height() < full - 150)
app("org.other.app")
check("another app: the whole room", height() == full)
tell("tap 180 130"); time.sleep(1.5)
check("there, opening one brings the keyboard, as before", up() and height() < full - 150)
picture("other")
tell("nav search"); time.sleep(1.2)
check("put away there too", not up())
tell("tap 180 668"); time.sleep(1.5)
check("and back at a tap on the box", up())
tell("nav search"); time.sleep(1); app("org.telegram.desktop2"); tell("tap 180 300"); time.sleep(1)
check("another app in front: a tap there doesn't bring it", not up())
app("org.stiff.app", 380)
tell("tap 180 130"); time.sleep(2)
check(f"one that won't shrink ({height()}): keyboard up", up() and 445 < height() < full)
picture("stiff")
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
