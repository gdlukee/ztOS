"""Runs inside box.sh's box (APPS=ztfiles): the SD card in Files' places, with
ztos-card's word for it made up here: open, taken out safely, in use, back."""
import os, shutil, subprocess, sys, time
OUT, HOME, CARDS = "/tmp/out", "/tmp/home", "/run/ztos-card"
CARD = "/run/media/luke/MY CARD"
os.makedirs(f"{HOME}/.config/ztmetro", exist_ok=True)
open(f"{HOME}/.config/ztmetro/config", "w").write("lock = off\ntheme = dark\n")
os.makedirs(f"{HOME}/Pictures")	# (the first picture would add this line to places)
os.makedirs(CARD); os.makedirs(CARDS)
open(f"{CARD}/on the card.txt", "w").write("hello")


def card(*lines):
    with open(f"{CARDS}/new.tmp", "w") as f: f.write("\n".join(lines) + "\n")
    os.rename(f"{CARDS}/new.tmp", f"{CARDS}/mmcblk0p1")


card("open", "MY CARD", CARD)
# what asks systemd, answers here: OUT/answer is its exit code
open(f"{OUT}/bin/systemctl", "w").write('#!/bin/sh\necho "$*" >> /tmp/out/asked\nsleep 1\nexit $(cat /tmp/out/answer)\n')
open(f"{OUT}/answer", "w").write("0")
log = open(f"{OUT}/log", "wb")
p = subprocess.Popen([f"{OUT}/ztmetro"], stdout=log, stderr=log, env={**os.environ, "GSK_RENDERER": "cairo", "GTK_A11Y": "none"})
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


asked = lambda: open(f"{OUT}/asked").read() if os.path.exists(f"{OUT}/asked") else ""
for _ in range(100):
    if os.path.exists("/tmp/run/ztmetro.ctl"): break
    time.sleep(.1)
time.sleep(8)
tell("down 1 180 600"); [tell(f"move 1 180 {y}") for y in range(560, 100, -60)]; tell("up 1"); time.sleep(1.3)
tell("launch ztfiles"); time.sleep(2.2)
tap(253, 180); picture("places")
CARD_Y, OUT_Y, SAID = 273, 332, 34	# the card's line, the one to take it out, and what a word above moves them by
tap(100, OUT_Y, .5); picture("closing")
check("take out safely: systemd is asked", "start ztos-card-close@mmcblk0p1.service" in asked())
card("closed", "MY CARD", ""); time.sleep(2.5); picture("closed")
tap(100, CARD_Y + SAID, .5); check("a closed card opens again at a tap", "start ztos-card@mmcblk0p1.service" in asked())
card("open", "MY CARD", CARD); time.sleep(2.5)
open(f"{OUT}/answer", "w").write("1"); tap(100, OUT_Y, 3); picture("busy")
check("in use: asked, and the card still there", asked().count("start ztos-card-close@") == 2)
tap(100, CARD_Y + 2 * SAID, 1.5); picture("inside")
tell("nav back"); time.sleep(.8)
os.remove(f"{CARDS}/mmcblk0p1"); shutil.rmtree(CARD); time.sleep(1.5); picture("gone")
# the folder on screen follows what happens in it
open(f"{OUT}/answer", "w").write("0")
tell("home"); time.sleep(1.5); os.makedirs(f"{HOME}/A"); time.sleep(.2)
card("open", "MY CARD", CARD); os.makedirs(CARD); open(f"{CARD}/new.txt", "w").write("x")
shown = lambda: open(f"{OUT}/log", errors="replace").read().count("showing app 'ztfiles'")
before = shown()
tell("notifyh ztfiles|Files|MY CARD|SD card, 59GB free. Tap to see it."); time.sleep(1)
tap(180, 40, 2.5); picture("from-banner")	# (tap first: a screenshot has a banner of its own)
check("a tap on the card's notification opens Files", shown() == before + 1)
p2 = subprocess.run(["pkill", "ztfiles"]); time.sleep(1.2)
tell("launch ztfiles /tmp/home/A"); time.sleep(2.2); picture("empty")
os.makedirs(f"{HOME}/A/inside"); open(f"{HOME}/A/inside/f.txt", "w").write("x"); time.sleep(2); picture("grown")
tap(180, 268, 1.5); tell("down 1 180 268"); time.sleep(.8); tell("up 1"); time.sleep(.6); picture("held")
shutil.rmtree(f"{HOME}/A"); tell("nav back"); time.sleep(3); picture("away")
check("a folder that goes away: Files goes home", p.poll() is None and subprocess.run(["pgrep", "ztfiles"], stdout=subprocess.DEVNULL).returncode == 0)
check("still running", p.poll() is None)
p.terminate()
sys.exit(bad)
