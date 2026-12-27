"""Runs inside power-menu.sh's box."""
import glob, os, shutil, subprocess, sys, time
OUT = "/tmp/out"
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log)
bad = 0


def text():
    return open(f"{OUT}/log", errors="replace").read()


def tell(line):
    with open("/tmp/run/ztmetro.ctl", "w") as f:
        f.write(line + "\n")


def key(ms):
    tell("powerkey down"); time.sleep(ms / 1000); tell("powerkey up")


def asked():
    try:
        return open(f"{OUT}/asked").read().split("\n")[:-1]
    except FileNotFoundError:
        return []


def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True)
    bad |= not good


def picture(name, do):
    """the last frame DO leads to (a still screen draws none)"""
    for f in glob.glob("/tmp/ztrec/*"):
        os.remove(f)
    tell("record 2600"); do(); time.sleep(1.2)
    shots = sorted(glob.glob("/tmp/ztrec/*.ppm"))
    if shots:
        shutil.copy(shots[-1], f"{OUT}/{name}.ppm")


def screen():
    on, off = text().rfind("screen on"), text().rfind("screen off")
    return "off" if off > on else "on"


for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl") or p.poll() is not None:
        break
    time.sleep(.1)
time.sleep(float(os.environ.get("SETTLE", "9")))
if p.poll() is not None:
    print("FAIL it did not stay up:", text()[-1500:]); sys.exit(1)
def black(path):
    return not any(open(path, "rb").read()[15:])


for f in glob.glob("/tmp/ztrec/*"):
    os.remove(f)
tell("record 1500"); tell("powerkey down"); time.sleep(.15); n = len(glob.glob("/tmp/ztrec/*")); tell("powerkey up"); time.sleep(1)
shots = sorted(glob.glob("/tmp/ztrec/*.ppm"))
check("let go: the picture is black before the screen is off", bool(shots) and black(shots[-1]) and screen() == "off")
key(150); time.sleep(.2); tell("record 1500"); time.sleep(.8); shots = sorted(glob.glob("/tmp/ztrec/*.ppm"))
check("and is back when it wakes", bool(shots) and not black(shots[-1]) and screen() == "on")
key(60); time.sleep(.01); key(60); time.sleep(.9); check("two quick presses: off and on again", screen() == "on")
menus = lambda: text().count("power key: held")
key(150); time.sleep(.8); check("a short press turns the screen off", screen() == "off" and menus() == 0)
key(150); time.sleep(.8); check("a short press turns it on, and it stays on", screen() == "on" and menus() == 0)
picture("menu", lambda: key(1000)); check("held: the menu opens and the screen stays on", screen() == "on" and menus() == 1)
check("nothing is asked for yet", asked() == [])
W = int(os.environ.get("MIDDLE", "180"))
rows = [140, 192, 244, 296]
tell(f"tap {W} {rows[3]}"); time.sleep(.6); check("cancel asks for nothing", asked() == [])
tell(f"tap {W} {rows[0]}"); time.sleep(.6); check("and the menu is gone", asked() == [])
RECOVERY = ["busctl --system call org.freedesktop.login1 /org/freedesktop/login1 "
            "org.freedesktop.login1.Manager SetRebootParameter s recovery", "reboot"]
for i, want in enumerate((["poweroff"], ["reboot"], RECOVERY)):
    n = len(asked())
    key(1000); time.sleep(.6); tell(f"tap {W} {rows[i]}"); time.sleep(.6)
    check(f"button {i + 1} asks for: {want[-1]}{' (recovery)' * (len(want) - 1)}", asked()[n:] == want)
n = len(asked())
key(1000); time.sleep(.8); picture("pressed", lambda: tell(f"down 7 {W} {rows[1]}")); check("a finger down asks for nothing yet", asked()[n:] == [])
tell(f"move 7 {W} {rows[1] + 200}"); time.sleep(.2); tell("up 7"); time.sleep(.5); check("sliding off and lifting: nothing", asked()[n:] == [])
picture("released", lambda: tell(f"down 7 {W} {rows[2]}")); tell(f"move 7 {W} {rows[2] - 8}"); time.sleep(.1); tell("up 7"); time.sleep(.5)
check("lifting from the button asks", asked()[n:] == RECOVERY)
n = len(asked())
key(1000); time.sleep(.6); tell(f"tap {W} {rows[0] + 26}"); time.sleep(.4); check("between two buttons: nothing", asked()[n:] == [])
tell("dialog_close"); time.sleep(.4)
key(1000); time.sleep(.6); key(150); time.sleep(.8); check("a short press with the menu up turns the screen off", screen() == "off")
key(150); time.sleep(.8); tell(f"tap {W} {rows[0]}"); time.sleep(.5); check("and the menu does not come back", asked()[n:] == [] and screen() == "on")
key(150); time.sleep(.8); m = menus(); key(1000); time.sleep(.6); check("held from a dark screen: the menu too", menus() == m + 1 and screen() == "on")
tell("dialog_close"); time.sleep(.4); tell("powerkey up"); time.sleep(.5); check("a release without a press does nothing", screen() == "on")
picture("other", lambda: tell("dialog hello|a dialog of an app|ok|dismiss|"))
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
