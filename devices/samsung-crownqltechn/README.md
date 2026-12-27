# ztOS on the Samsung Galaxy Note9, Snapdragon (crownqltechn)

Mainline Linux on the Snapdragon 845 Note9, currently on ztOS 0.2.3. It follows
the [main ztOS repo](https://github.com/Zerone-Laboratories/ztOS) and started from
the [Galaxy S9 port](../samsung-starqltechn/README.md). Everything here was tried
on one phone, an **SM-N9600**. It's a work in progress, so don't expect a
daily driver yet.

> **There's no install guide yet, and please don't follow the S9's one on a
> Note9.** `scripts/`, `docker/` and `userspace/` here are still straight
> copies from the S9. The partitions aren't the same (user data is `sda29`
> here, `sda28` on the S9), and the flashing scripts only accept an S9 recovery.

## What works

| Part | Status | Notes |
|---|---|---|
| Boot | Works | Samsung's bootloader, then U-Boot, then the kernel |
| Display | Works | S6E3HA8, 1440x2960 |
| Touchscreen | Works | the `s6sy761` driver |
| Memory | Works | All 6 GB (U-Boot only passed on the S9's 4). The 8 GB model would also show 6 for now |
| GPU | Seems to work | Smooth, but acceleration was never properly checked |
| Vibration | Works | All patterns feel the same |
| Wi-Fi | Works | BCM4361. Wi-Fi Direct is turned off, see below |
| Bluetooth | Partial | Pairing works with `bluetoothctl`; the page in Settings doesn't |
| SIM, 4G | Works | |
| Calls | Works | Sound both ways. The screen turns off at your ear |
| Speakers | Works | The bottom one sounds a bit muffled. **No speaker protection, so start quiet** |
| Headphones (3.5 mm) | Works | |
| Microphones | Works | Top and bottom |
| Sensors | Works | Accelerometer, light, proximity, magnetometer, compass |
| Screen rotation | Works | Some apps always stay upright, see below |
| Boot screen | Works | The ztOS logo with a live list of what's starting |
| Battery level | Works | |
| Charging | Partial | Between 0.5 and 1.2 A so far, no fast charging |
| Notification light | Works | Red while charging, green when full, blinks red when low |
| Sleep | Not working | The screen turns off but the phone never really sleeps, so the battery drains |
| USB | Mostly works | The computer sees the phone (USB 2.0). It started working by itself, nobody knows why yet. The phone doesn't hand out an address, so no network over the cable for now |
| Android apps | Works | Through Waydroid. Android calls itself a Galaxy S21, that's ztOS's own setting |
| S Pen | Not started | |
| Cameras | Not started | No mainline drivers for them |

Not tried yet: SMS, GPS, microSD.

## What's different from the S9

- **Sensors** get their power from PM8998 GPIO 1, not TLMM GPIO 8.
- **Speaker amps** are MAX98512 rev B, with some registers moved around. The
  fix is [`max98512-revb.patch`](kernel/max98512-revb.patch).
- **24-bit sound plays very quietly**, and I don't know why yet. A
  [WirePlumber rule](phone/home/luke/.config/wireplumber/wireplumber.conf.d/51-note9-speakers.conf)
  keeps everything at 16-bit.
- **Wi-Fi Direct is off.** Its setup timed out every time Wi-Fi came back on,
  and froze the screen for 1.5 seconds on wake-up. One
  [driver option](phone/etc/modprobe.d/note9-wifi-direct-off.conf) fixes it.

- **The display only shows a new picture when it's told to**, so the boot
  screen has to ask for a refresh whenever its list changes.
- **Screen rotation** has [its own helper](overlay/usr/local/bin/zrn-iio-orient).
  It only uses the motion sensor while the screen is on and rotation isn't locked.
  The sensor sits a quarter turn round in this phone, so upright reads as "left-up".
- **Call sound** is device 11 here, not 6 as on the S9
  ([`q6voiced.conf`](overlay/usr/share/q6voiced/q6voiced.conf)). The rotation
  helper also handles the proximity sensor, and only during calls.

## Keeping up with ztOS

`main` here is an untouched copy of the main ztOS repo, and the Note9 work is on
`starqltechn-port`. To bring in what's new:

```sh
git remote add upstream https://github.com/Zerone-Laboratories/ztOS.git  # once
git fetch upstream
git switch starqltechn-port
git merge upstream/main
```

Then build an update for the phone, see [`update/`](update/README.md).

## What's where

| | |
|---|---|
| [`kernel/`](kernel/) | The Note9 device tree, the kernel config and the patches |
| [`boot/`](boot/) | Builds the boot image |
| [`initramfs/`](initramfs/) | The first bit of Linux that runs, which finds the system |
| [`phone/`](phone/) | Settings changed on the phone itself. The build doesn't install these yet |
| [`update/`](update/) | Updates a phone that already runs ztOS, with an undo |
| `overlay/`, `vendor/` | Mostly the S9's, and they work here too |

`sdm845-samsung-crownqltechn.dts` is the device tree to edit, and
`.built.dts` is a copy of what was really compiled. For now, changes have to
go into both.

## Still rough

- `build-kernel.sh` doesn't apply the speaker amp patch by itself yet.
- Plenty of files keep the S9's names (`starq`, `s9p`). That's on purpose: the
  parts find each other by name, and ztOS updates keep merging cleanly. What
  you see on the phone says Note9.
- Wi-Fi firmware has to be copied in by hand from the phone's own stock
  firmware. It's Samsung's, so it isn't in this repository.

## Thanks

To [Zerone Laboratories](https://github.com/Zerone-Laboratories/ztOS) for ztOS,
[Davitekk's S9 port](https://github.com/Davitekk/ztOS), which this started from, [sdm845-mainline](https://gitlab.com/sdm845-mainline/linux),
postmarketOS, and the
[Galaxy S9+ mainline port](https://github.com/SheroAbi/galaxy-s9plus-mainline-linux).
