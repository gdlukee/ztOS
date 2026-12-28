"""Runs inside power-menu.sh's box: the action centre pulled down over the
volume's banner and over a notification's; both still do what they did."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
open(f"{OUT}/bin/pactl", "w").write("#!/bin/bash\necho \"$*\" >> /tmp/out/pactl\n")
os.chmod(f"{OUT}/bin/pactl", 0o755)
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log)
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
    tell("screenshot"); time.sleep(1.3)
    d = f"{HOME}/Pictures/Screenshots"
    new = max((f"{d}/{f}" for f in os.listdir(d)), key=os.path.getmtime)
    shutil.copy(new, f"{OUT}/{name}.png")
    # the brightness of a few rows, for the checks
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", new, "-vf", "scale=36:74,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return raw


def swipe(y0, y1, x0=180, x1=180, n=10):
    tell(f"down 1 {x0} {y0}", *[f"move 1 {x0 + (x1 - x0) * i // n} {y0 + (y1 - y0) * i // n}" for i in range(1, n + 1)], "up 1")
    time.sleep(1.2)


far = lambda a, b: sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"):
        break
    time.sleep(.1)
time.sleep(8)
swipe(600, 100); time.sleep(.5)
start = picture("start")
swipe(4, 500); panel = picture("panel")
check("the panel opens from the bar", far(start, panel) > 8)
swipe(560, 60); again = picture("again")
check("and closes", far(start, again) < 6)
tell("volumekey up"); time.sleep(.6)
vol = picture("volume")
swipe(20, 500); got = picture("over-volume")
check("pulled over the volume's banner", far(got, panel) < far(got, start) and far(got, start) > 8)
swipe(560, 60); time.sleep(.5)
tell("notify Test|Title|Some text"); time.sleep(.8)
swipe(30, 520); got = picture("over-note")
check("pulled over a notification's banner", far(got, start) > 8)
swipe(560, 60); time.sleep(.5)
tell("notify Test|Second|Other text"); time.sleep(.6)
note = picture("note")
tell("tap 180 30"); time.sleep(.9)
gone = picture("tapped")
check("a tap still puts a notification away", far(gone[:36 * 4], start[:36 * 4]) < far(note[:36 * 4], start[:36 * 4]))
check("and does not open the panel", far(gone, start) < 6)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
