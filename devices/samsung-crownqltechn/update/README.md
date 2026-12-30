# updating ztOS on a Note9 that already runs it

this replaces ztOS's own programs over SSH. nothing is flashed or erased, and the
kernel, firmware, modem, Wi-Fi settings and installed packages stay as they are.
`<phone>` below is `user@address`.

## update

on the computer:

```sh
devices/samsung-crownqltechn/update/build-update.sh
scp out/note9-ztos-update-<commit>.tar <phone>:
```

look first (this changes nothing), then install:

```sh
ssh -t <phone> 'tar xf note9-ztos-update-<commit>.tar && sudo note9-ztos-update/note9-ztos-update check'
ssh -t <phone> 'sudo note9-ztos-update/note9-ztos-update install'
```

everything it replaces is saved in `/var/lib/note9-update` first. a settings file
that was changed on the phone is kept, and the installer says which one.

keep the phone charged above 50 % and don't switch it off while it installs.

## going back

if the screen stays black but the phone is still on Wi-Fi:

```sh
ssh -t <phone> 'sudo note9-ztos-update undo'
```

Wi-Fi goes off five minutes after the screen, unless "Suspend Wi-Fi on sleep" is
off in Settings. if the phone can't be reached, press power once or plug in a
charger and try again.

## if Wi-Fi is gone too

this is done from recovery, with the cable in. it only touches ztOS's own
partition, Android stays as it is.

1. hold Volume Down + Power until the phone goes black, then straight away hold
   Volume Up + Bixby + Power until recovery shows.
2. check that this prints `/dev/block/sda30`. **stop if it prints anything else.**

   ```sh
   adb root
   adb shell 'readlink -f /dev/block/by-name/ztos'
   ```
3. open the system:

   ```sh
   adb shell 'mkdir -p /tmp/zr && mount -t ext4 /dev/block/by-name/ztos /tmp/zr && mount --bind /dev /tmp/zr/dev && mount -t proc proc /tmp/zr/proc && echo ready'
   ```
4. once it says `ready`, put the old version back:

   ```sh
   adb shell 'chroot /tmp/zr /usr/bin/env PATH=/usr/local/sbin:/usr/local/bin:/usr/bin /usr/bin/bash /usr/local/sbin/note9-ztos-update undo'
   ```
5. when it says `done: the old version is back`, restart:

   ```sh
   adb shell 'sync; umount /tmp/zr/proc /tmp/zr/dev /tmp/zr; reboot'
   ```

on a phone without the [split](../dualboot/README.md), ztOS is in `userdata`
(sda29) and there is no `ztos`.

## the boot screen

it's the ztOS logo with a live list of what's starting. to turn it off or on
again:

```sh
ssh -t <phone> 'sudo touch /etc/ztos/nosplash'
ssh -t <phone> 'sudo rm -f /etc/ztos/nosplash'
```

## screen rotation

rotation lock in quick settings keeps the screen upright. some apps, like the
phone and the camera, always stay upright. to turn it off for good, put
`rotation = off` in `~/.config/ztmetro/config` and restart.

## things from outside this repository

- **the [zrn SDK](https://github.com/Zerone-Laboratories/zrn-sdk)**, which the
  store needs, is built in at the version ztOS picked.
- **`zrn` itself** comes from the
  [store's repository](https://github.com/Zerone-Laboratories/ztOS-apprepo),
  because the one ztOS picked can't open newer apps like WhatsApp.
- **system packages** ztOS has started using are added with `pacman` before
  anything else, so the phone needs internet. nothing installed gets upgraded,
  and undo leaves them in place.

## what's in an update

the shell and its apps, system files, services, both SDKs, the Android setup
files and the packages, the same as in a full ztOS image. it can't build the
kernel, the modem services or the Android runtime yet. if ztOS changes one of
those, `build-update.sh` stops and says which.
