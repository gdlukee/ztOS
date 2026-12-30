# ztOS on the Samsung Galaxy Note9, Snapdragon (crownqltechn)

mainline Linux on the Snapdragon 845 Note9. it's based on the
[main ztOS repo](https://github.com/Zerone-Laboratories/ztOS), currently
0.2.3-BETA-1.3. the first files for this phone came from Davitekk's
[Snapdragon S9 port](../samsung-starqltechn/README.md), which isn't in the main
repo yet.

everything here was tried on one phone, an **SM-N9600** with 6 GB of RAM. it's
usable, but still a work in progress.

> **there's no install guide yet, and please don't follow the S9's one on a
> Note9.** `scripts/`, `docker/` and `userspace/` are still straight copies from
> the S9. the partitions aren't the same, and the flashing scripts only accept an
> S9 recovery.

## what works

| part | status | notes |
|---|---|---|
| start menu | works | picks ztOS or Android, recovery or Download mode, see [`dualboot/`](dualboot/README.md) |
| display | works | S6E3HA8, 1440x2960, smooth brightness. a short grey flicker was seen once while changing it |
| touchscreen | works | the `s6sy761` driver |
| memory | works | all 6 GB. the 8 GB model would also show 6 for now |
| GPU | seems to work | smooth, but acceleration was never properly checked |
| vibration | works | all patterns feel the same |
| Wi-Fi | works | BCM4361. Wi-Fi Direct is off, see below |
| hotspot | works | 2.4 and 5 GHz, under hotspot in Settings. shares the phone's Wi-Fi, 130 Mbit/s measured on 5 GHz. sharing mobile data isn't tried yet |
| Bluetooth | partial | pairing works with `bluetoothctl`, the page in Settings doesn't |
| SIM, 4G | works | the signal comes back after the tray was out |
| calls | works | sound both ways, also when they come in with the screen off. the screen turns off at your ear |
| speakers | works | the bottom one sounds a bit muffled. **there's no speaker protection, so start quiet** |
| headphones (3.5 mm) | works | |
| microphones | works | top and bottom |
| sensors | works | accelerometer, light, proximity, magnetometer, compass |
| screen rotation | works | some apps always stay upright |
| battery | works | level and temperature |
| charging | partial | up to 1.5 A from a wall charger and 0.5 A from a computer, less when warm or cold. the wall charger still needs a proper test. no fast charging |
| notification light | works | red while charging, green when full, blinks red when low |
| power off, restart | works | |
| sleep | not working | the screen turns off but the phone never fully sleeps, so the battery drains |
| USB | partial | the computer sees the phone (USB 2.0), but it doesn't hand out an address, so there's no network over the cable |
| Android apps | works | through Waydroid. Android calls itself a Galaxy S21, that's ztOS's own setting |
| microSD | works | opens by itself, under places in Files. tried with a 64 GB card in FAT32 (exFAT and ext4 should open too): 26 MB/s write, 74 MB/s read. "take out safely" closes it |
| S Pen | not started | |
| cameras | not started | there are no mainline drivers for them |

not tried yet: SMS, GPS.

## what's different from the S9

- **sensors** get their power from PM8998 GPIO 1. on the S9 it's TLMM GPIO 8.
- **speaker amps** are MAX98512 rev B, with some registers moved around. the fix
  is [`max98512-revb.patch`](kernel/max98512-revb.patch).
- **24-bit sound plays very quietly**, and the cause isn't known yet. a
  [WirePlumber rule](phone/home/luke/.config/wireplumber/wireplumber.conf.d/51-note9-speakers.conf)
  keeps everything at 16-bit.
- **Wi-Fi Direct is off.** its setup timed out every time Wi-Fi came back on, and
  froze the screen for 1.5 seconds on wake-up. a
  [driver option](phone/etc/modprobe.d/note9-wifi-direct-off.conf) turns it off.
- **the display only shows a new picture when it's told to**, so the boot screen
  asks for a refresh whenever its list changes.
- **screen rotation** has [its own helper](overlay/usr/local/bin/zrn-iio-orient).
  the sensor sits a quarter turn round in this phone, so upright reads as
  "left-up". the helper only uses it while the screen is on and rotation isn't
  locked, and it also watches the proximity sensor during calls.
- **call sound** is device 11, and 6 on the S9
  ([`q6voiced.conf`](overlay/usr/share/q6voiced/q6voiced.conf)).
- **charging** speed is set by
  [a small service](overlay/usr/local/sbin/ztos-note9-charge) whenever a cable
  goes in, and stays under the limits in Samsung's device tree.

## keeping up with ztOS

`main` is a copy of the main ztOS repo, and the Note9 work is on
`crownqltechn-port`. to bring in what's new:

```sh
git remote add upstream https://github.com/Zerone-Laboratories/ztOS.git  # once
git fetch upstream
git switch crownqltechn-port
git merge upstream/main
```

then build an update for the phone, see [`update/`](update/README.md).

anything that helps other phones too goes to the main repo as its own small pull
request, starting from `upstream/main`.

## what's where

| | |
|---|---|
| [`kernel/`](kernel/) | the device tree, the kernel config and the patches |
| [`boot/`](boot/) | builds the boot image, with U-Boot and its patches |
| [`dualboot/`](dualboot/README.md) | the start menu, and the tools that put ztOS and Android in one boot image |
| [`initramfs/`](initramfs/) | the first bit of Linux that runs, which finds the system |
| [`update/`](update/README.md) | updates a phone that already runs ztOS, with an undo |
| [`battery/`](battery/) | writes down where the battery goes, and tests the charging |
| [`phone/`](phone/) | settings changed on the phone itself. the build doesn't install these yet |
| `overlay/`, `vendor/` | system files. many are the S9's, and they work here too |

`sdm845-samsung-crownqltechn.dts` is the device tree to edit, and `.built.dts` is
a copy of what was really compiled. for now, changes have to go into both.

## still rough

- `build-kernel.sh` doesn't apply the speaker amp patch by itself yet.
- plenty of files keep the S9's names (`starq`, `s9p`). the parts find each other
  by name, and ztOS updates keep merging cleanly this way. what you see on the
  phone says Note9.
- the Wi-Fi firmware has to be copied in by hand from the phone's own stock
  firmware. it's Samsung's, so it isn't in this repository.

## thanks

to [Zerone Laboratories](https://github.com/Zerone-Laboratories/ztOS) for ztOS,
[Davitekk](https://github.com/Davitekk/ztOS) for the Snapdragon S9 port,
[sdm845-mainline](https://gitlab.com/sdm845-mainline/linux), postmarketOS, and the
[Galaxy S9+ mainline port](https://github.com/SheroAbi/galaxy-s9plus-mainline-linux).
