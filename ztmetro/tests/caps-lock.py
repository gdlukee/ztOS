"""Runs inside power-menu.sh's box (APPS=chat-app.py): shift is for one letter,
tapped twice it stays on, and one more tap lets go. Only letters are locked."""
import os, shutil, struct, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "GSK_RENDERER": "cairo", "GTK_A11Y": "none"})
bad = 0


def tell(line, wait=.05):
    with open("/tmp/run/ztmetro.ctl", "w") as f:
        f.write(line + "\n")
    time.sleep(wait)


def picture(name):
    tell("screenshot", 1.2)
    d = f"{HOME}/Pictures/Screenshots"
    new = max((f"{d}/{f}" for f in os.listdir(d)), key=os.path.getmtime)
    shutil.copy(new, f"{OUT}/{name}.png")
    return struct.unpack(">II", open(new, "rb").read(24)[16:])


text = lambda: open(f"{OUT}/log", errors="replace").read()
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1", 1.5)
tell("launch python3 /tmp/out/bin/chat-app.py org.other.app")
for _ in range(100):
    if "showing app 'org.other.app'" in text(): break
    time.sleep(.1)
time.sleep(1.5)
tell("tap 180 130", 1.5)
w, h = picture("lower"); scale = w / 360
osk = int(open("/tmp/run/ztmetro-osk").read().split()[0])
low = float(os.environ.get("NAV", "48"))	# the nav bar under the keyboard
row = lambda n: h / scale - low - osk + (n + .5) * osk / 4
unit = 360 / 10
KEYS = {c: (unit * (i + .5), 0) for i, c in enumerate("qwertyuiop")}
KEYS |= {c: (unit * (i + 1), 1) for i, c in enumerate("asdfghjkl")}
KEYS |= {c: (unit * (i + 2), 2) for i, c in enumerate("zxcvbnm")}
KEYS |= {"^": (unit * .6, 2), "<": (unit * 9.4, 2), "#": (unit * .6, 3), " ": (180, 3)}


def press(keys, gap=.12):
    for k in keys:
        x, r = KEYS[k]
        tell(f"tap {x:.0f} {row(r):.0f}", gap)


def check(what, keys, want):
    global bad
    press(keys); time.sleep(.3)
    try: got = open(f"{OUT}/typed").read()
    except OSError: got = ""
    good = got == want
    print("PASS" if good else "FAIL", what, "" if good else f"({got!r}, wanted {want!r})", flush=True)
    bad |= not good
    press("<" * len(got)); time.sleep(.3)


check("plain letters", "abc", "abc")
check("shift once: one capital", "^abc", "Abc")
press("^"); time.sleep(.6)
check("shift, and off again after a moment", "^abc", "abc")
press("^^"); picture("caps")
check("shift twice: all capitals, space and backspace as ever", "ab cd<e", "AB CE")
check("still on for the next word", "hey", "HEY")
press("##"); check("still on after the symbols", "ok", "OK")
press("^"); picture("off")
check("one tap: off", "abc", "abc")
press("^^"); tell("nav search", 1); tell("tap 180 668", 1.5)
check("put away and back: off", "abc", "abc")
print("PASS" if p.poll() is None else "FAIL", "still running")
bad |= p.poll() is not None
p.terminate()
sys.exit(bad)
