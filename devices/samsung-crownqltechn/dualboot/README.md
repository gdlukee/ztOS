# ztOS and Android on one Note9

ztOS lives in the partition `ztos` (sda30), Android in `userdata` (sda29). Both
start from `boot`: U-Boot checks both, shows a menu (the Volume keys move, Power
chooses), and starts ztOS by itself after 5 seconds.

When a charger switches the phone on, the menu starts Android instead: it shows
the charging screen and leaves the phone off. ztOS can still be chosen.

The menu also restarts into the recovery and into Samsung's Download mode (for
Odin), only when Power is pressed on them. From ztOS itself:
`sudo systemctl reboot --reboot-argument=recovery`, or `=download`.

On the laptop, USB cable in, phone in Android or recovery:

    note9-switch menu                 both systems
    note9-switch menu new-boot.img    both, with a new Android boot image
    note9-switch ztos                 only ztOS
    note9-switch android [boot.img]   only Android

`note9-pack` makes the combined image. It reads `ztos.img`, `android.img` and
`u-boot-menu.bin` from `~/Documents/Samsung/Note9/switch`.

Flashing an Android `boot.img` or a whole ROM zip the ordinary way replaces the
menu; `note9-switch menu boot.img` puts it back. Other Android partitions are
not shared with ztOS. Never flash a storage table (PIT) again: it would undo the split.

The menu is `dualboot.c` in `../boot/u-boot/0008-*.patch`. `test/menu.sh U-BOOT-TREE
picture.png` tries its buttons on the laptop and draws the screen; `make-logo.py`
makes `logo.h` from U-Boot's own logo.
