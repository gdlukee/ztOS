# ztOS on the Samsung Galaxy Note9, Snapdragon (crownqltechn)

Mainline Linux on the Snapdragon 845 Note9, built on top of the
[Galaxy S9 port](../samsung-starqltechn/README.md). Everything here was tried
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
| GPU | Seems to work | Smooth, but acceleration was never properly checked |
| Vibration | Works | All patterns feel the same |
| Wi-Fi | Works | BCM4361. Wi-Fi Direct is turned off, see below |
| Bluetooth | Partial | Pairing works with `bluetoothctl`; the page in Settings doesn't |
| SIM, 4G | Works | |
| Calls | Partial | They connect, but there's no sound yet |
| Speakers | Works | The bottom one sounds a bit muffled. **No speaker protection, so start quiet** |
| Headphones (3.5 mm) | Works | |
| Microphones | Works | Top and bottom |
| Sensors | Works | Accelerometer, light, proximity, magnetometer, compass |
| Battery level | Works | |
| Charging | Partial | Works, but slowly (0.5 A) |
| Sleep | Not working | The screen turns off but the phone never really sleeps, so the battery drains |
| USB | Not working | The computer doesn't see the phone at all |
| S Pen | Not started | |
| Cameras | Not started | No mainline drivers for them |

Not tried yet: SMS, GPS, microSD, the notification light.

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

## What's where

| | |
|---|---|
| [`kernel/`](kernel/) | The Note9 device tree, the kernel config and the patches |
| [`boot/`](boot/) | Builds the boot image |
| [`initramfs/`](initramfs/) | The first bit of Linux that runs, which finds the system |
| [`phone/`](phone/) | Settings changed on the phone itself. The build doesn't install these yet |
| `overlay/`, `vendor/` | Mostly the S9's, and they work here too |

`sdm845-samsung-crownqltechn.dts` is the device tree to edit, and
`.built.dts` is a copy of what was really compiled. For now, changes have to
go into both.

## Still rough

- `build-kernel.sh` doesn't apply the speaker amp patch by itself yet.
- The system is still built with the S9's target name, so the phone calls
  itself a Galaxy S9 in Settings.
- Wi-Fi firmware has to be copied in by hand from the phone's own stock
  firmware. It's Samsung's, so it isn't in this repository.

## Thanks

To [Davitekk's S9 port](https://github.com/Davitekk/ztOS), which this is
based on, [sdm845-mainline](https://gitlab.com/sdm845-mainline/linux),
postmarketOS, and the
[Galaxy S9+ mainline port](https://github.com/SheroAbi/galaxy-s9plus-mainline-linux).
