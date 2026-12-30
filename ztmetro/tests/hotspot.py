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
case $1 in stop) rm -f /run/ztos-hotspot/state; sleep "$(cat /tmp/out/slow 2>/dev/null || echo 0)" ;; *) printf 'state=on\\ndevices=0\\nvia=wifi\\n' > /run/ztos-hotspot/state ;; esac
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
conf = lambda: dict(l.split("=", 1) for l in open(CONF).read().splitlines()) if os.path.exists(CONF) else {}	# (one block= at most, here)
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.3)
tell("launch ztsettings hotspot"); time.sleep(3); picture("first")
SETUP_OFF, SETUP_ON, GUEST, BLOCKED = 419, 437, 459, 477	# (OFF: with the refused start's line)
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
open(f"{OUT}/slow", "w").write("5"); tap(*SWITCH, 3); tap(*SWITCH, 2.5); picture("ending"); tap(*SWITCH, 1)
check("off shows before the service is done: on again is asked at once", asked()[2:] == ["start ztos-hotspot.service", "stop ztos-hotspot.service", "start ztos-hotspot.service"])
os.remove(f"{OUT}/slow"); time.sleep(4); tap(*SWITCH, 3)
ASKED = len(asked())
open(f"{OUT}/refuse", "w"); tap(*SWITCH, 3); picture("refused"); os.remove(f"{OUT}/refuse")
check("a start that fails leaves it off", asked()[ASKED:] == ["start ztos-hotspot.service"])
# setup: the name typed, the band and mobile data picked, then saved. (y is found on the page: 28 below --render)
tap(100, SETUP_OFF); picture("setup")
tap(180, 170, 1.5); tap(17, 503, .6); tap(330, 670, .6); tap(330, 670, 1.2)	# (q, then Enter to "Password", then Enter puts the keyboard away)
tap(180, 332); tap(180, 380); tap(330, 386); picture("chosen"); tap(100, 452); picture("saved")
check("setup: name, band and mobile data saved, the password as it was",
    conf() == {**made, "name": made["name"] + "q", "band": "5", "data": "no"} and len(asked()) == ASKED + 1)
tell("nav back"); time.sleep(1.5)
# guests
tap(*SWITCH, 2.5)
G = "/run/ztos-hotspot/guests"
open(G, "w").write("02:00:00:00:00:01|10.43.0.20|Galaxy-S23|1500000|523000\nnonsense|x|y|1|2\n")
open(STATE, "w").write("state=on\ndevices=1\nvia=wifi\nband=5\n"); time.sleep(1.8); picture("guests")
tap(100, GUEST, 1.5); picture("guest")
KICK = f"{os.environ.get('XDG_RUNTIME_DIR', '/tmp/run')}/ztos-hotspot-kick"
tap(100, 367, .6); check("remove: the service is told which", os.path.exists(KICK) and open(KICK).read() == "02:00:00:00:00:01\n")
tap(100, 425, .6); check("block: kept in the file, with its name", conf().get("block") == "02:00:00:00:00:01|Galaxy-S23" and conf()["band"] == "5")
open(G, "w").close(); open(STATE, "w").write("state=on\ndevices=0\nvia=wifi\nband=5\n"); time.sleep(1.8); picture("left")
tell("nav back"); time.sleep(1.5); tap(100, SETUP_ON, 1.5); picture("blocked")
tap(100, BLOCKED); check("unblock", "block" not in conf() and conf()["data"] == "no")
check("none of it restarts the hotspot", len(asked()) == ASKED + 2)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
