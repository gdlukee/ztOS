#!/bin/bash
# menu.sh U-BOOT-TREE [PICTURE.png]: the start menu's buttons and screen, on the laptop
set -euo pipefail
U=$(readlink -f "$1"); PNG=${2:+$(readlink -m "$2")}; H=$(dirname "$(readlink -f "$0")"); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
B=$U/board/samsung/starqltechn; bad=0
grep -v '^#include' "$B/dualboot.c" > "$W/body.c"; cp "$B/logo.h" "$B/letters.h" "$W/"
gcc -w -fsanitize=address,undefined -fno-sanitize=alignment -I "$W" -o "$W/menu" "$H/menu.c"
export ASAN_OPTIONS=detect_leaks=0 GIVEN="console=null batt_temp=341 androidboot.revision=11"
t() { local r; r=$("$W/menu" "$2" 2>&1 | tail -1); if [[ $r == "$1"* ]]; then echo "PASS $3: $r"; else echo "FAIL $3: $r"; bad=1; fi; }
# the messages take half a second before the buttons count
t "ztos at 5.5" "X0-0" "nothing pressed"
t "ztos at 5.5" "P0-1500" "Power held from switching on"
t "ztos at 2.0" "P2000-2200" "Power"
t android "D1000-1200 P2000-2100" "Down, Power"
t "ztos at 2.0" "U1000-1200 P2000-2100" "Up at the top stays, Power"
t ztos "D1000-1200 U1500-1700 P2000-2100" "Down, Up, Power"
t ztos "D0-900 P2000-2100" "Down held from the start"
t ztos "U0-900 P2000-2100" "Up held from the start"
t android "D1000-3000 P4000-4100" "one long press moves once"
t "android at 16" "D1000-1200" "Down, then wait"
NO_UP=1 t android "D1000-1200 P2000-2100" "Volume Up not readable"
GIVEN= t ztos "P2000-2100" "no battery reading"
BAD=1 t ztos "P2000-2100" "damaged Android"
R="D1000-1100 D1300-1400" W3="$R D1600-1700"
t "restart with 03 at 2.0" "$R P2000-2100" "recovery"
t "restart with 2b at 2.0" "$W3 P2000-2100" "Download mode"
t "restart with 2b at 2.4" "$W3 D1900-2000 P2400-2500" "Down at the end stays"
t "ztos at 16.6" "$W3" "Download mode, but nobody presses Power: ztOS"
t "android at 2.4" "$R U1900-2000 P2400-2500" "back up from recovery"
C="$GIVEN androidboot.mode=charger"
GIVEN=$C t "android at 5.5" "X0-0" "switched on by the charger: Android's charging screen"
GIVEN=$C t "android at 5.5" "P0-1500" "charger, Power held from before"
GIVEN=$C t "ztos at 2.0" "U1000-1200 P2000-2100" "charger, Up, Power: ztOS"
GIVEN=$C t "android at 16" "D1000-1100 D1300-1400" "charger, left at Download mode: charging screen"
GIVEN="$GIVEN androidboot.mode=normal" t "ztos at 5.5" "X0-0" "an ordinary start"
for x in NOT_OURS DENIED HANGS LOST; do
	(export $x=1; t "ztos at 17.0" "$W3 P2000-2100" "Download mode can't be set ($x)"; exit $bad) || bad=1
done
if [ -n "$PNG" ]; then
	PIC=$W "$W/menu" "D1000-1100 D1300-1400 D1600-1700 P2000-2100" > /dev/null
	mkdir "$W/bad"; BAD=1 GIVEN="batt_temp=462" PIC=$W/bad "$W/menu" "P1200-1300" > /dev/null
	n=$(ls "$W"/f*.ppm | tail -2 | head -1); m=$(ls "$W"/bad/f*.ppm | tail -2 | head -1)
	ffmpeg -v error -y -i "$n" -i "$m" -filter_complex "[0]crop=1440:1500:0:0,scale=960:-2,pad=iw:ih+12:0:0:gray[a];[1]crop=1440:1500:0:0,scale=960:-2[b];[a][b]vstack" -frames:v 1 -update 1 "$PNG"
fi
exit $bad
