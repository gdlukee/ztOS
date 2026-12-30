"""Runs inside power-menu.sh's box (with ztsettings in OUT/bin): Settings > Wi-Fi
while a search takes 6 seconds, against a made-up nmcli. What is known shows at once."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
open(f"{OUT}/mac", "w").write("")
open(f"{OUT}/bin/nmcli", "w").write(r'''#!/bin/bash
echo "$*" >> /tmp/out/nmcli
case "$*" in
"radio wifi") sleep $(cat /tmp/out/radio 2>/dev/null || echo 0); echo enabled ;;
*"SECURITY device wifi list --rescan no") echo "*:5GHz:80:WPA2"; echo " :cafe:40:WPA2" ;;
*"SECURITY device wifi list") sleep 6; echo "*:5GHz:80:WPA2"; echo " :library:60:WPA2"; echo " :cafe:40:WPA2" ;;
*"IN-USE,SSID device wifi list"*) echo "*:5GHz" ;;
*"UUID,TYPE connection show") echo 22222222-2222-2222-2222-222222222222:802-11-wireless ;;
*"802-11-wireless.ssid connection show"*) printf '%s\n' 22222222-2222-2222-2222-222222222222 cafe ;;
esac
''')
os.chmod(f"{OUT}/bin/nmcli", 0o755)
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


for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"):
        break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
asked = lambda: open(f"{OUT}/nmcli").read().split("\n")
tell("launch ztsettings"); time.sleep(3)
picture("hub")
tell("tap 100 " + os.environ.get("HUB", "455")); time.sleep(.9)
picture("early")
tell("down 1 150 350"); time.sleep(1); tell("up 1"); time.sleep(.3)
picture("held")
time.sleep(5)
picture("late")
tell("tap 100 " + os.environ.get("ITEM", "480")); time.sleep(1.5)
check("the menu stays with its network when the list changes", any("connection up" in l or "wifi connect" in l for l in asked()) and not any("library" in l for l in asked()))
picture("after")
late = len(asked())
open(f"{OUT}/radio", "w").write("5")
subprocess.run(["pkill", "-x", "ztsettings"]); time.sleep(1)
tell("launch ztsettings wifi"); time.sleep(2.5)
picture("unanswered")
tell("tap 315 151"); time.sleep(1)
check("the switch knows it's on before any answer", "radio wifi off" in asked()[late:])
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
