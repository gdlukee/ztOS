# Updating ztOS on a Note9 that already runs it

This replaces ztOS's own programs over SSH: no flashing, nothing is erased.
The kernel, firmware, modem, Wi-Fi settings and installed packages stay as
they are. `<phone>` below is `user@address`.

## Update

On the computer:

```sh
devices/samsung-crownqltechn/update/build-update.sh
scp out/note9-ztos-update-*.tar <phone>:
```

Look first (this changes nothing), then install:

```sh
ssh -t <phone> 'tar xf note9-ztos-update-*.tar && sudo note9-ztos-update/note9-ztos-update check'
ssh -t <phone> 'sudo note9-ztos-update/note9-ztos-update install'
```

Everything it replaces is saved in `/var/lib/note9-update` first. A settings
file you changed on the phone is kept, and it tells you which.

Keep the phone charged above 50 % and don't switch it off while it installs.

## Going back

If the screen stays black but the phone is still on Wi-Fi:

```sh
ssh -t <phone> 'sudo note9-ztos-update undo'
```

The phone switches Wi-Fi off five minutes after the screen, so if it can't be
reached, press power once or plug in a charger and try again.

## The boot screen

The ztOS logo with a live list of what's starting. To turn it off or on again:

```sh
ssh -t <phone> 'sudo touch /etc/ztos/nosplash'
ssh -t <phone> 'sudo rm -f /etc/ztos/nosplash'
```

## Screen rotation

The screen turns with the phone. Rotation lock in quick settings keeps it
upright. Some apps, like the phone and the camera, always stay upright. To turn
it off for good, put `rotation = off` in `~/.config/ztmetro/config` and restart.

## If Wi-Fi is gone too

From recovery, with the cable in. This only touches the Linux system on user
data.

1. Hold Volume Down + Power until the phone goes black, then straight away hold
   Volume Up + Bixby + Power until recovery shows.
2. Check that this prints `/dev/block/sda29`. **Stop if it prints anything else.**

   ```sh
   adb shell 'readlink -f /dev/block/by-name/userdata'
   ```
3. Open the system:

   ```sh
   adb shell 'umount /data 2>/dev/null; mkdir -p /tmp/zr && mount -t ext4 /dev/block/sda29 /tmp/zr && mount --bind /dev /tmp/zr/dev && mount -t proc proc /tmp/zr/proc && echo ready'
   ```
4. Once it says `ready`, put the old version back:

   ```sh
   adb shell 'chroot /tmp/zr /usr/bin/env PATH=/usr/local/sbin:/usr/local/bin:/usr/bin /usr/bin/bash /usr/local/sbin/note9-ztos-update undo'
   ```
5. When it says `done: the old version is back`, restart:

   ```sh
   adb shell 'sync; umount /tmp/zr/proc /tmp/zr/dev /tmp/zr; reboot'
   ```

## Things from outside this repository

- **The [zrn SDK](https://github.com/Zerone-Laboratories/zrn-sdk)**, which the
  store needs, is built in at the version ztOS picked.
- **`zrn` itself** comes from the
  [store's repository](https://github.com/Zerone-Laboratories/ztOS-apprepo). The
  one ztOS 0.2.3 picked can't open newer apps, like the current WhatsApp.
- **System packages** ztOS has started using are added with `pacman` before
  anything else, so the phone needs internet. Nothing installed gets upgraded,
  and undo leaves them in place.

## Is anything left out?

No. A phone that gets the update has what a full ztOS image has: the shell and
its apps, system files, services, both SDKs, the Android setup files and the
packages. If ztOS changes a part that this can't build yet (the kernel, the
modem services or the Android runtime, for example), `build-update.sh` stops
and says which.
