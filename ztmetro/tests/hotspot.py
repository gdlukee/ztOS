"""Runs inside power-menu.sh's box (APPS=ztsettings): Settings > hotspot, against
a made-up ztos-hotspot.service that only writes down what it was asked."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
STATE, CONF = "/run/ztos-hotspot/state", f"{HOME}/.config/ztmetro/hotspot"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
os.makedirs(f"{HOME}/Pictures/Screenshots"); os.makedirs("/run/ztos-hotspot")
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
open(f"{OUT}/bin/systemctl", "w").write('''#!/bin/bash
echo "$*" >> /tmp/out/asked
sleep 1
[ ! -e /tmp/out/refuse ] || exit 1
case $1 in stop) rm -f /run/ztos-hotspot/state ;; *) printf 'state=on\\ndevices=0\\nvia=wifi\\n' > /run/ztos-hotspot/state ;; esac
''')
os.chmod(f"{OUT}/bin/systemctl", 0o755)
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "ZT_HOTSPOT_TOOL": "/usr/bin/true"})
bad = 0


def tell(*lines):
    for line in lines:
        with open("/tmp/run/ztmetro.ctl", "w") as f: f.write(line + "\n")
        time.sleep(.05)


def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True)
    bad |= not good


def picture(name):
    tell("screenshot"); time.sleep(1.1)
    d = f"{HOME}/Pictures/Screenshots"
    shutil.copy(max((f"{d}/{f}" for f in os.listdir(d)), key=os.path.getmtime), f"{OUT}/{name}.png")


def tap(x, y, wait=1.0):
    tell(f"tap {x} {y}"); time.sleep(wait)


asked = lambda: [l for l in open(f"{OUT}/asked").read().split("\n") if "ztos-hotspot" in l] if os.path.exists(f"{OUT}/asked") else []
conf = lambda: dict(l.split("=", 1) for l in open(CONF).read().splitlines()) if os.path.exists(CONF) else {}
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.3)
tell("launch ztsettings hotspot"); time.sleep(3); picture("first")
SWITCH = (350, 142)	# (the page is 28 lower than in --render: the status bar)
made = conf()
tap(*SWITCH, .5)
check("the password shown first is the one it keeps", made and conf() == made)
check("on: a name and password made up and kept", len(conf().get("password", "")) == 10 and conf().get("name", "").startswith("ztOS "))
check("only the owner can read them", os.path.exists(CONF) and os.stat(CONF).st_mode & 0o777 == 0o600)
check("on: the service is started, once", asked() == ["start ztos-hotspot.service"])
tap(*SWITCH, 2.5); picture("on")
check("tapped again while it is starting: nothing more asked", len(asked()) == 1)
tap(*SWITCH, 3)
check("off: the service is stopped", asked()[1:] == ["stop ztos-hotspot.service"] and not os.path.exists(STATE))
open(f"{OUT}/refuse", "w"); tap(*SWITCH, 3); picture("refused"); os.remove(f"{OUT}/refuse")
check("a start that fails leaves it off", asked()[2:] == ["start ztos-hotspot.service"])
tap(180, 330, 1.5)	# (in "Name", the refused start's line above it)
tap(17, 503, .6); tap(330, 670, .6); tap(330, 670, 1.2)	# (q, then Enter to "Password", then Enter puts the keyboard away)
picture("typed"); tap(100, 427); picture("saved")
check("a name typed and saved, the password as it was", conf() == {**made, "name": made["name"] + "q"} and len(asked()) == 3)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
