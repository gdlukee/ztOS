"""Runs inside power-menu.sh's box (APPS=field-app.py): an app that still asks
for the keyboard while it is being left must not take the shell down."""
import os, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "GSK_RENDERER": "cairo", "GTK_A11Y": "none"})
text = lambda: open(f"{OUT}/log", errors="replace").read()


def tell(line):
    try:	# (not waiting for a shell that is gone)
        fd = os.open("/tmp/run/ztmetro.ctl", os.O_WRONLY | os.O_NONBLOCK)
        os.write(fd, (line + "\n").encode()); os.close(fd)
    except OSError:
        pass
    time.sleep(.01)


for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600")
for y in range(560, 100, -60): tell(f"move 1 180 {y}"); time.sleep(.05)
tell("up 1"); time.sleep(1.5)
rounds = 0
for wait in (0, .02, .05, .1, .2, .3, .5, .8):
    tell(f"launch python3 /tmp/out/bin/field-app.py round{rounds}")
    for _ in range(80):
        if f"showing app 'round{rounds}'" in text(): break
        time.sleep(.1)
    time.sleep(1.2)
    if p.poll() is not None: break
    tell("tap 180 300"); time.sleep(wait); tell("home"); time.sleep(1.2)
    if p.poll() is not None: break
    rounds += 1
shown = text().count("keyboard shown")
print("PASS" if shown else "FAIL", f"the app did ask for the keyboard ({shown} times)")
print("PASS" if p.poll() is None else "FAIL", f"the shell lives after {rounds} rounds (exit {p.poll()})")
ok = shown and p.poll() is None
p.terminate()
sys.exit(not ok)
