"""Runs inside power-menu.sh's box."""
import glob, os, select, shutil, socket, subprocess, sys, time
OUT = "/tmp/out"
os.makedirs("/tmp/run", exist_ok=True)
ear = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); ear.bind("/tmp/run/ztos-sounds.sock")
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
LOCK = 3


def heard(within):
    """seconds until the lock sound, or None"""
    start = time.time()
    while (left := start + within - time.time()) > 0:
        if select.select([ear], [], [], left)[0] and ear.recv(9)[0] == LOCK:
            return time.time() - start


def last():
    shots = sorted(glob.glob("/tmp/ztrec/*.ppm"))
    return shots[-1] if shots else None


def android():
    return open(f"{OUT}/android").read().split()  # each time the helper was asked


open(f"{OUT}/slow", "w").write("1.5")
offs = text().count("screen off"); told = len(android()) if os.path.exists(f"{OUT}/android") else 0
tell("record 1500"); tell("powerkey down"); time.sleep(.15)
while select.select([ear], [], [], 0)[0]:
    ear.recv(9)
tell("powerkey up"); t = heard(1.2)
check(f"let go: the lock is heard at once ({t and round(t, 2)} s), Android still busy", t is not None and t < .2 and text().count("screen off") == offs)
time.sleep(.3); check("and the picture is black by then", bool(last()) and black(last()) and text().count("screen off") == offs)
time.sleep(2.4); check("the display follows once Android sleeps", text().count("screen off") == offs + 1 and android()[told:].count("screen-off") == 1)
check("the lock was heard only once", heard(.1) is None)
key(150); time.sleep(.3); tell("record 1500"); time.sleep(.8)
check("the picture is back when it wakes", bool(last()) and not black(last()) and screen() == "on")
offs = text().count("screen off"); told = len(android()); key(100); time.sleep(.4); tell("tap 180 192"); key(100); time.sleep(.2); tell("record 2000"); time.sleep(2.2)
check("pressed again while Android goes to sleep: on at once, and it stays on", text().count("screen off") == offs and "woken before it was off" in text() and not black(last()))
check("and Android is told so", "sync" in android()[told:])
os.remove(f"{OUT}/slow")
key(150); time.sleep(.8); check("after that it goes off as ever", screen() == "off"); key(150); time.sleep(.8)
menus = lambda: text().count("power key: held")
key(150); time.sleep(.8); check("a short press turns the screen off", screen() == "off" and menus() == 0)
key(150); time.sleep(.8); check("a short press turns it on, and it stays on", screen() == "on" and menus() == 0)
picture("menu", lambda: key(1000)); check("held: the menu opens and the screen stays on", screen() == "on" and menus() == 1)
check("nothing is asked for yet", asked() == [])
W = int(os.environ.get("MIDDLE", "180"))
rows = [140, 192, 244, 296]
tell(f"tap {W} {rows[3]}"); time.sleep(.6); check("cancel asks for nothing", asked() == [])
tell(f"tap {W} {rows[0]}"); time.sleep(.6); check("and the menu is gone", asked() == [])
def slide(a, b):
    tell(f"down 3 {W} {a}"); [tell(f"move 3 {W} {a + (b - a) * k // 8}") for k in range(1, 9)]; time.sleep(.15); tell("up 3")
RECOVERY = ["busctl --system call org.freedesktop.login1 /org/freedesktop/login1 "
            "org.freedesktop.login1.Manager SetRebootParameter s recovery", "reboot"]
for i, want in enumerate((["poweroff"], ["reboot"], RECOVERY)):
    n = len(asked())
    key(1000); time.sleep(.6); tell(f"tap {W} {rows[i]}"); time.sleep(.6)
    if i == 0:	# power off: a curtain to slide down, which is what asks
        time.sleep(.4); picture("curtain", lambda: None)
        check("power off: the curtain comes down, nothing asked for", asked()[n:] == [])
        key(150); time.sleep(.7); check("the power key puts it away, the screen stays on", asked()[n:] == [] and screen() == "on")
        key(1000); time.sleep(.6); tell(f"tap {W} {rows[0]}"); time.sleep(.8)
        slide(300, 340); time.sleep(.6); check("a short slide: it stays", asked()[n:] == [])
        slide(300, 60); time.sleep(.8); check("pushed back up: gone", asked()[n:] == [])
        tell(f"tap {W} 600"); slide(300, 650); time.sleep(2); check("nothing to slide after that", asked()[n:] == [])
        tell("nav back"); time.sleep(.5)
        key(1000); time.sleep(.6); tell(f"tap {W} {rows[0]}"); time.sleep(.8)
        slide(250, 640); time.sleep(.9); picture("goodbye", lambda: None); time.sleep(1.5)
        check("asked for once", asked()[n:] == ["poweroff"])
        tell(f"powerkey down"); time.sleep(.1); tell("powerkey up"); time.sleep(.5); check("goodbye: the power key does nothing", screen() == "on")
        time.sleep(20); check("the phone did not go off: not stuck there", "did not shut down" in text())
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
tell("screen off"); time.sleep(.8); check("off by itself (the idle way) works too", screen() == "off"); tell("screen on"); time.sleep(.8)
picture("other", lambda: tell("dialog hello|a dialog of an app|ok|dismiss|"))
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
