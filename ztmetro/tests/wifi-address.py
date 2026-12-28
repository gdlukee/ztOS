"""Runs inside power-menu.sh's box (with ztsettings in OUT/bin): Settings'
"Random address" switch, against a made-up nmcli that keeps the setting in a file."""
import os, shutil, subprocess, sys, time
OUT, HOME = "/tmp/out", "/tmp/home"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
open(f"{OUT}/mac", "w").write("")
open(f"{OUT}/bin/nmcli", "w").write(r'''#!/bin/bash
echo "$*" >> /tmp/out/nmcli
m=$(cat /tmp/out/mac)
# the profile of the network "5GHz" is called "home", as on the first Note9
H=11111111-1111-1111-1111-111111111111 C=22222222-2222-2222-2222-222222222222
case "$*" in
"radio wifi") echo enabled ;;
*"IN-USE,SSID device wifi list"*) echo " :cafe"; echo "*:5GHz" ;;
*"device wifi list"*) echo "*:5GHz:80:WPA2"; echo " :cafe:40:WPA2" ;;
*"UUID,TYPE connection show") echo "$H:802-11-wireless"; echo "$C:802-11-wireless"; echo 33333333-3333-3333-3333-333333333333:gsm ;;
*"connection.uuid,802-11-wireless.ssid connection show $H $C") printf '%s\n' $H 5GHz "" $C cafe ;;
*"TYPE,STATE,CONNECTION device") echo wifi:connected:home ;;
*"connection show uuid $H") echo "connection.autoconnect:yes"; echo "802-11-wireless.cloned-mac-address:$m" ;;
*"DEVICE,TYPE device") echo wlp1s0:wifi ;;
*"GENERAL.CON-UUID device show"*) echo GENERAL.CON-UUID:$H ;;
*GENERAL.HWADDR*) [ "$m" = stable ] && echo 'GENERAL.HWADDR:02\:00\:00\:00\:00\:99' || echo 'GENERAL.HWADDR:02\:00\:00\:00\:00\:01'; echo "IP4.ADDRESS[1]:192.168.1.43/24" ;;
*"connection modify uuid $H"*) [ -e /tmp/out/refuse-nm ] && exit 1; shift 4; echo "$2" > /tmp/out/mac; [ "$1" = 802-11-wireless.cloned-mac-address ] ;;
*"connection up"*) sleep .3 ;;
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


H = "11111111-1111-1111-1111-111111111111"
asked = lambda: open(f"{OUT}/nmcli").read().split("\n")
mac = lambda: open(f"{OUT}/mac").read().strip()
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"):
        break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.5)
tell("launch ztsettings wifi"); time.sleep(4)
picture("list")
tell("tap 150 " + os.environ.get("ROW", "290")); time.sleep(2)
picture("off")
SW = os.environ.get("SW", "555")
tell(f"tap 300 {SW}"); time.sleep(2.5)
check("on: the setting is made", mac() == "stable")
m = [l for l in asked() if "connection modify" in l]
check("and the phone's name is kept back", len(m) == 1 and "ipv4.dhcp-send-hostname no" in m[0] and "ipv6.dhcp-send-hostname no" in m[0])
check("and the network is joined again", sum(f"connection up uuid {H}" in l for l in asked()) == 1)
picture("on")
tell(f"tap 300 {SW}"); time.sleep(2.5)
m = [l for l in asked() if "connection modify" in l]
check("off: the phone's own address and name", mac() == "permanent" and "ipv4.dhcp-send-hostname yes" in m[-1])
open(f"{OUT}/refuse-nm", "w").close()
tell(f"tap 300 {SW}"); time.sleep(2.5)
check("refused: nothing changes, and it isn't joined again", mac() == "permanent" and sum(f"connection up uuid {H}" in l for l in asked()) == 2)
picture("refused")
tell("launch ztsettings"); time.sleep(3)
picture("hub")
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
