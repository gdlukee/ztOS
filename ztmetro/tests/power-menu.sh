#!/bin/bash
# power-menu.sh ZTMETRO [OUT-DIR]: the power key and its menu, on a phone, in a
# box of its own: no buses, nothing of /run, /sys read only, and a systemctl
# that only writes down what it was asked. The phone's own screen is not touched.
set -u
BIN=$(readlink -f "$1") OUT=$(readlink -m "${2:-/tmp/power-menu}")
rm -rf "$OUT"; mkdir -p "$OUT/bin"
cp "$BIN" "$OUT/ztmetro"; cp "$(dirname "$(readlink -f "$0")")/power-menu.py" "$OUT/"
printf '#!/bin/sh\necho "$*" >> /tmp/out/asked\n' > "$OUT/bin/systemctl"; printf '#!/bin/sh\necho "busctl $*" >> /tmp/out/asked\n[ ! -e /tmp/out/refuse ]\n' > "$OUT/bin/busctl"; printf '#!/bin/sh\necho "$1" >> /tmp/out/android\n[ "$1" != screen-off ] || sleep "$(cat /tmp/out/slow 2>/dev/null || echo 0.05)"\n' > "$OUT/bin/ztos-waydroid-power"; chmod 755 "$OUT/bin/"*
exec bwrap --unshare-all --die-with-parent --clearenv --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/bin /bin \
	--ro-bind /etc /etc --ro-bind /sys /sys --proc /proc --dev /dev --dev-bind /dev/dri /dev/dri \
	--tmpfs /tmp --bind "$OUT" /tmp/out --tmpfs /run --dir /tmp/run --dir /tmp/home --dir /tmp/ztrec \
	--setenv PATH /tmp/out/bin:/usr/bin --setenv HOME /tmp/home --setenv XDG_RUNTIME_DIR /tmp/run \
	--setenv WLR_BACKENDS headless --setenv WLR_RENDERER gles2 --setenv WLR_RENDER_DRM_DEVICE /dev/dri/renderD128 \
	--setenv ZTMETRO_SCALE "${SCALE:-1.5}" --setenv TZ UTC python3 /tmp/out/power-menu.py
