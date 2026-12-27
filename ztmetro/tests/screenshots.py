"""Runs inside power-menu.sh's box: screenshots and screen recording."""
import glob, os, shutil, struct, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
CFG = f"{HOME}/.config/ztmetro/config"
open(CFG, "w").write("ring_volume = 50\nlock = off\nrotation = on\nrotation = on\nrotation_lock = 0\ntheme = dark\n")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log)
bad = 0
text = lambda: open(f"{OUT}/log", errors="replace").read()


def tell(*lines):
    for line in lines:
        with open("/tmp/run/ztmetro.ctl", "w") as f:
            f.write(line + "\n")
        time.sleep(.05)


def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True)
    bad |= not good


def shots():
    return sorted(glob.glob(f"{HOME}/Pictures/Screenshots/*.png"), key=os.path.getmtime)


def size(path):
    return struct.unpack(">II", open(path, "rb").read(24)[16:])


def volume():
    return [l.split("=")[1].strip() for l in open(CFG) if l.startswith("ring_volume")][-1:]


on = lambda: text().rfind("screen on") >= text().rfind("screen off")
films = lambda: glob.glob(f"{HOME}/Videos/Recordings/*.mp4")
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl") or p.poll() is not None:
        break
    time.sleep(.1)
time.sleep(9)
if p.poll() is not None:
    print("FAIL it did not stay up:", text()[-1500:]); sys.exit(1)
check("GTK apps are told the theme", "color-scheme prefer-dark" in open(f"{OUT}/theme").read())
tell("powerkey down", "volumekey down"); time.sleep(.3); tell("volumekey up", "powerkey up"); time.sleep(1.2)
check("power, then volume down: one picture, the screen stays on", len(shots()) == 1 and on())
check("and the volume is as it was", volume() == ["50"])
check("the whole screen, no scraps left", bool(shots()) and size(shots()[-1]) == (540, 1110) and not glob.glob(f"{HOME}/Pictures/Screenshots/*.part"))
tell("volumekey down"); time.sleep(.15); tell("powerkey down"); time.sleep(.3); tell("powerkey up", "volumekey up"); time.sleep(1.2)
check("volume down, then power: another", len(shots()) == 2 and on())
check("and the volume is put back", volume() == ["50"])
tell("powerkey down"); time.sleep(.1); tell("volumekey down"); time.sleep(1.2); tell("powerkey up", "volumekey up"); time.sleep(.8)
check("both held long: no power menu, just a picture", len(shots()) == 3 and "power key: held" not in text())
tell("volumekey down"); time.sleep(1.3); tell("powerkey down"); time.sleep(.1); tell("powerkey up", "volumekey up"); time.sleep(1)
check("power long after volume down: the screen goes off, no picture", len(shots()) == 3 and not on())
tell("screenshot"); time.sleep(.6); check("no picture of a dark screen", len(shots()) == 3)
tell("powerkey down", "powerkey up"); time.sleep(.8); check("and it wakes as ever", on())
# (a swipe up opens the lock screen: no passcode here; it never turns)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
tell("orient 90"); time.sleep(2); tell("screenshot"); time.sleep(1.2)
print("     sideways size:", size(shots()[-1]), "of", len(shots()), [l[-70:] for l in text().split("\n") if "orient" in l][-3:])
shutil.copy(shots()[0], f"{OUT}/upright.png"); shutil.copy(shots()[-1], f"{OUT}/sideways.png")
tell("orient auto"); time.sleep(1)
tell("screenrecord"); time.sleep(.8); check("recording runs", os.path.exists(f"{OUT}/recorder") and "recording: started" in text() and not films())
tell("screenrecord"); time.sleep(.8); check("stopped: the film is there", len(films()) == 1 and "recording: saved" in text())
time.sleep(1); tell("screenrecord"); time.sleep(.6); tell("powerkey down", "powerkey up"); time.sleep(1)
check("the screen going off ends a recording", len(films()) == 2 and not on())
tell("powerkey down", "powerkey up"); time.sleep(.8)
open(f"{OUT}/broken", "w").close(); tell("screenrecord"); time.sleep(.8)
check("a recorder that fails is said", "recording: NOT saved" in text() or text().count("recording: started") == 2)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
