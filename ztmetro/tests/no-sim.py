"""Runs inside power-menu.sh's box: what the status bar and the action centre
say of the SIM (pictures), and that the bars only sweep while it searches."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
os.makedirs("/run/ztoscorenetworking")
def modem(**k):
    s = {"sim": "ready", "operator": "", "bars": 0, "registered": "none", "tech": "", "airplane": 0, "data": 0, "data_on": 1, **k}
    open("/run/ztoscorenetworking/status", "w").write("".join(f"{a}={b}\n" for a, b in s.items()))
modem(sim="absent")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log)
bad = 0
def tell(*lines):
    for line in lines:
        with open("/tmp/run/ztmetro.ctl", "w") as f: f.write(line + "\n")
        time.sleep(.05)
def check(what, good):
    global bad
    print("PASS" if good else "FAIL", what, flush=True); bad |= not good
def picture(name):
    tell("screenshot"); time.sleep(1.2)
    d = f"{HOME}/Pictures/Screenshots"
    f = max((f"{d}/{f}" for f in os.listdir(d)), key=os.path.getmtime); shutil.copy(f, f"{OUT}/{name}.png")
def cpu():	# (a sweep draws the row again several times a second)
    s = open(f"/proc/{p.pid}/stat").read().rsplit(")")[1].split(); return int(s[11]) + int(s[12])
def busy(t=4):
    a = cpu(); time.sleep(t); return cpu() - a
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
tell("down 1 180 4"); [tell(f"move 1 180 {y}") for y in range(60, 700, 80)]; tell("up 1"); time.sleep(1.5)
picture("absent"); time.sleep(5); still = busy()
modem(registered="searching"); tell("modem"); time.sleep(1); picture("searching"); time.sleep(5); sweep = busy()
check(f"no SIM: nothing sweeps ({still} ticks, searching {sweep})", still * 2 < sweep)
modem(sim="pin"); tell("modem"); time.sleep(1); picture("pin")
modem(registered="home", operator="TEST", bars=4, tech="4G"); tell("modem"); time.sleep(2.5); picture("home")
check("still running", p.poll() is None)
p.terminate(); sys.exit(bad)
