# ztOS and Android on one Note9

ztOS lives in its own partition, `ztos` (sda30), and Android in `userdata`
(sda29). both kernels and the start menu share `boot` (sda20).

## the start menu

the Volume keys move and Power chooses. ztOS starts by itself after 5 seconds.

- when a charger switches the phone on, the menu picks Android, because that has
  the charging screen. ztOS can still be chosen.
- recovery and Samsung's Download mode (for Odin) are in the menu too. they only
  start when Power is pressed on them.
- ztOS can restart into both:

```sh
sudo systemctl reboot --reboot-argument=recovery
sudo systemctl reboot --reboot-argument=download
```

## changing what starts

on the laptop, with the USB cable in and the phone in Android or recovery:

| | |
|---|---|
| `note9-switch menu` | both systems |
| `note9-switch menu new-boot.img` | both, with a new Android boot image |
| `note9-switch ztos` | only ztOS |
| `note9-switch android [boot.img]` | only Android, or any complete boot image |

it writes only `boot`, checks what it wrote, and puts the old image back if that
failed. then the phone restarts.

the images are read from `~/Documents/Samsung/Note9/switch-current`: `ztos.img`,
`android.img` and `u-boot-menu.bin`. another folder can be set with
`NOTE9_IMAGES`. `menu` makes a new `menu.img` there with `note9-pack`, and
remembers the Android image it was given, so keep a copy of a `menu.img` that
works.

## flashing something for Android

- **a boot.img:** `note9-switch menu new-boot.img`.
- **a whole ROM zip:** flash it in recovery as usual. it replaces the menu, so
  stay in recovery and run `note9-switch menu` with the `boot.img` from that same
  zip.
- **a kernel zip (AnyKernel, KernelSU):** it expects a plain Android `boot`, so
  don't flash it over the menu. put its kernel into the ROM's `boot.img` first,
  then use that one with `note9-switch menu`.
- **another complete image**, like a UEFI test: `note9-switch android image.img`.
  `menu` would save it as the Android one. to go back, use the same command with
  the `menu.img` that worked.

formatting data in recovery only erases Android.

> **never flash a storage table (PIT), or let Odin re-partition.** it can undo
> the split and erase both systems.

if nothing starts, hold Volume Up + Bixby + Power for recovery and run
`note9-switch` from there.

## the menu's own code

the menu is `dualboot.c` in `../boot/u-boot/0008-*.patch`.
`test/menu.sh U-BOOT-TREE picture.png` tries its buttons on the laptop and draws
the screen. `make-logo.py` makes `logo.h` from U-Boot's own logo.
