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
t android "U1000-1200 P2000-2100" "Up, Power"
t ztos "D1000-1200 U1500-1700 P2000-2100" "Down, Up, Power"
t ztos "D0-900 P2000-2100" "Down held from the start"
t ztos "U0-900 P2000-2100" "Up held from the start"
t android "D1000-3000 P4000-4100" "one long press moves once"
t "android at 16" "D1000-1200" "Down, then wait"
NO_UP=1 t android "D1000-1200 P2000-2100" "Volume Up not readable"
GIVEN= t ztos "P2000-2100" "no battery reading"
BAD=1 t ztos "P2000-2100" "damaged Android"
if [ -n "$PNG" ]; then
	PIC=$W "$W/menu" "D1200-1300 P1500-1600" > /dev/null
	mkdir "$W/bad"; BAD=1 GIVEN="batt_temp=462" PIC=$W/bad "$W/menu" "P1200-1300" > /dev/null
	n=$(ls "$W"/f*.ppm | tail -2 | head -1); m=$(ls "$W"/bad/f*.ppm | tail -2 | head -1)
	ffmpeg -v error -y -i "$n" -i "$m" -filter_complex "[0]crop=1440:1240:0:0,scale=960:-2,pad=iw:ih+12:0:0:gray[a];[1]crop=1440:1240:0:0,scale=960:-2[b];[a][b]vstack" -frames:v 1 -update 1 "$PNG"
fi
exit $bad
