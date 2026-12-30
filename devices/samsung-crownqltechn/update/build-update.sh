#!/bin/bash
# build an update package for a Note9 that already runs ztOS, on the laptop.
# nothing is sent to the phone.
#
#   devices/samsung-crownqltechn/update/build-update.sh [--base COMMIT]
#       -> out/note9-ztos-update-<commit>.tar
#
# The shell is built twice, from the commit the phone's system was made from
# (--base) and from HEAD, against that system's own libraries. only what
# differs goes into the package. Needs clang, lld and the system root the
# installer left in build/ztos/starqltechn/root (read only, never changed).
set -euo pipefail
cd "$(dirname "$0")/../../.."
TOP=$PWD
BASE=ca3c327		# the ztOS the phone's image was built from
[ "${1:-}" = --base ] && BASE=$2
R=$TOP/build/ztos/starqltechn/root
[ -f "$R/usr/lib/pkgconfig/wlroots-0.20.pc" ] || { echo "no system root at $R" >&2; exit 1; }
[ -z "$(git status --porcelain -uno -- ztmetro os rootfs devices/samsung-crownqltechn/overlay)" ] ||
	{ echo "uncommitted changes: commit them first, the package is made from HEAD" >&2; exit 1; }
REV=$(git rev-parse --short HEAD)
W=$TOP/build/note9-update
rm -rf "$W"; mkdir -p "$W/bin" "$TOP/out"

GCCDIR=$(ls -d "$R"/usr/lib/gcc/aarch64-unknown-linux-gnu/* | head -1)
cat > "$W/bin/xcc" <<X
#!/bin/bash
exec clang --target=aarch64-unknown-linux-gnu --sysroot="$R" --gcc-install-dir="$GCCDIR" -fuse-ld=lld -Wl,--allow-shlib-undefined "\$@"
X
cat > "$W/bin/pkg-config" <<X
#!/bin/bash
export PKG_CONFIG_SYSROOT_DIR="$R" PKG_CONFIG_LIBDIR="$R/usr/lib/pkgconfig:$R/usr/share/pkgconfig"
for a; do case \$a in --variable=*) unset PKG_CONFIG_SYSROOT_DIR; echo "$R\$(/usr/bin/pkg-config "\$@")"; exit ;; esac; done
exec /usr/bin/pkg-config "\$@"
X
chmod +x "$W/bin/"*

# stage COMMIT OUT: puts together what a system built from COMMIT would have,
# in the installer's order (shell, common files, this phone's files)
stage() {
	local rev=$1 out=$2 src=$2.src
	echo "building $rev (log: $out.log)"
	rm -rf "$src"; mkdir -p "$src" "$out"
	# (before the Note9 had a folder, its image was made with the S9's)
	local dev=devices/samsung-crownqltechn
	git cat-file -e "$rev:$dev" 2>/dev/null || dev=devices/samsung-starqltechn
	git archive "$rev" ztmetro ial os rootfs sdk android/waydroid $dev VERSION | tar -x -C "$src"
	sed -i -E 's#(^|[[:space:]])/(usr|etc)/#\1$(DESTDIR)/\2/#g' "$src/ztmetro/Makefile"
	( cd "$src/ztmetro" && PATH=$W/bin:$PATH make -j"$(( ($(nproc) + 1) / 2 ))" CC=xcc CXX="xcc --driver-mode=g++" CFLAGS=-O2 \
		HOST_MACHINE=b700 HOST_ELF=b700 ZTMETRO_COMMIT="$(git -C "$TOP" rev-parse --short "$rev")" \
		DESTDIR="$out" install install-browser ) > "$out.log" 2>&1 ||
		{ tail -20 "$out.log" >&2; echo "$rev did not build" >&2; exit 1; }
	cp -a "$src/os/overlay/." "$src/rootfs/overlay/." "$src/$dev/overlay/." "$out/"
	mkdir -p "$out/vendor/ztos"; cp -a "$src/$dev/vendor/ztos/." "$out/vendor/ztos/"
	local v; v=$(tr -d ' \n' < "$src/VERSION")
	sed -i -e "s/^PRETTY_NAME=.*/PRETTY_NAME=\"ztOS $v\"/" -e "s/^VERSION=.*/VERSION=\"$v\"/" \
		-e "s/^VERSION_ID=.*/VERSION_ID=\"$v\"/" -e "s/^BUILD_ID=.*/BUILD_ID=\"${v#*-}\"/" "$out/etc/os-release"
	# the rest of an image, as the installer lays it down
	mkdir -p "$out/usr/share/ztos" "$out/usr/lib/pkgconfig" "$out/usr/local/lib" "$out/usr/share/ztos-waydroid"
	sed "s/\"version\": \"[^\"]*\"/\"version\": \"${v%%-*}\"/" "$src/ial/gsi.json" > "$out/usr/share/ztos/gsi.json"
	cp -a "$src/ial/lib/ztos-ial.pc" "$out/usr/lib/pkgconfig/"
	cp -a "$src/sdk" "$out/usr/local/lib/ztos-sdk"
	local f w=$src/android/waydroid
	# use the installer's list from that same commit, since an image only
	# gets the files its installer names
	local list; list=$(git show "$rev:installer/ztos_installer/build.py" |
		sed -n '/^for f in install\.sh strip-image\.sh/,/; do$/p' | sed 's/^for f in//; s/; do$//' | tr -d '\\\n')
	[ -n "$list" ] || { echo "$rev: the installer's list of Android files is gone" >&2; exit 1; }
	for f in $list; do
		[ ! -e "$w/$f" ] || cp -a "$w/$f" "$out/usr/share/ztos-waydroid/"
	done
	# Android's setup copies these from the folder above once. give a phone that
	# has done it the new ones too
	install -Dm755 "$w/power.sh" "$out/usr/local/bin/ztos-waydroid-power"
	install -Dm755 "$w/ztos-waydroid-boot" "$out/usr/local/libexec/ztos-waydroid-boot"
	install -Dm644 "$w/ztos-waydroid-boot.service" "$out/etc/systemd/user/ztos-waydroid-boot.service"
	install -Dm755 "$w/ztos-waydroid-images" "$out/usr/lib/ztos/ztos-waydroid-images"
	install -Dm644 "$w/ztos-waydroid-images.service" "$out/usr/lib/systemd/system/ztos-waydroid-images.service"
	# /etc/os-release is a link to this one, as in every Arch system
	mkdir -p "$out/usr/lib"; mv "$out/etc/os-release" "$out/usr/lib/os-release"
}

# parts of an image this doesn't build. they haven't changed since the phone's
# image, so stop if one ever does
S9=devices/samsung-starqltechn
LEFT=$(git diff --name-only "$BASE" HEAD -- android/push android/atl prebuilts/ztOSAndroidRuntimeV1 prebuilts/ztos-media \
	os/fonts os/apps apps/music ial/bin ial/ztos_ial ial/spec ial/systemd ial/dbus ial/lib/ztos-ial.c ial/lib/ztos-ial.h \
	$S9/kernel $S9/boot $S9/initramfs $S9/userspace $S9/vendor $S9/layer.sh $S9/packages.txt)
[ -z "$LEFT" ] || { echo "changed in ztOS, but this does not package it yet:" >&2; echo "$LEFT" >&2; exit 1; }

# zrn-sdk runs the store and its apps. it has its own repo, and the installer
# uses a fixed commit of it, so use the same one
#
# that zrn can't read the store's newer packages (format 2). the store's repo
# has one that can
STORE_COMMIT=65c225174c9babc6b96049a2dea268e6cc238838
sdk() {
	local out=$1 src=$W/zrn-sdk want
	want=$(sed -n 's/^ZRN_SDK_COMMIT = "\([0-9a-f]\{40\}\)"$/\1/p' installer/ztos_installer/build.py)
	[ -n "$want" ] || { echo "no zrn-sdk commit in the installer" >&2; return 1; }
	echo "building zrn-sdk ${want:0:7} (log: $W/sdk.log)"
	( set -e; git init -q "$src"; cd "$src"
	  git fetch -q --depth 1 https://github.com/Zerone-Laboratories/zrn-sdk "$want"
	  git checkout -q --detach FETCH_HEAD; [ "$(git rev-parse HEAD)" = "$want" ]
	  PATH=$W/bin:$PATH make install CC=xcc PREFIX=/usr DESTDIR="$out"
	  rm "$out"/usr/lib/zrn-sdk/tools/zrnlib/*.py
	  git init -q "$W/store"; cd "$W/store"
	  git fetch -q --depth 1 https://github.com/Zerone-Laboratories/ztOS-apprepo $STORE_COMMIT
	  git checkout -q --detach FETCH_HEAD; [ "$(git rev-parse HEAD)" = $STORE_COMMIT ]
	  make -C client check; make -C client install PREFIX=/usr DESTDIR="$out" ) > "$W/sdk.log" 2>&1 ||
		{ tail -20 "$W/sdk.log" >&2; echo "zrn-sdk did not build" >&2; return 1; }
	find "$out" -name __pycache__ -prune -exec rm -rf {} +
}
sdk "$W/sdk" & sdk=$!
stage "$BASE" "$W/old" & old=$!
stage HEAD "$W/new" & new=$!
wait $old || exit 1
wait $new || exit 1
wait $sdk || exit 1
cp -a "$W/sdk/." "$W/new/"


P=$W/package/note9-ztos-update
mkdir -p "$P/files"
sum() { if [ -L "$1" ]; then echo "link:$(readlink "$1")"; elif [ -f "$1" ]; then sha256sum < "$1" | cut -d' ' -f1; else echo -; fi; }
( cd "$W/new" && find . \( -type f -o -type l \) -printf '%P\n' | LC_ALL=C sort ) | while IFS= read -r f; do
	new=$(sum "$W/new/$f")
	[ "$new" = "$(sum "$W/old/$f")" ] && continue
	kind=text
	[ -L "$W/new/$f" ] || [ "$(head -c4 "$W/new/$f" | od -An -tx1 | tr -d ' ')" != 7f454c46 ] || kind=elf
	mkdir -p "$P/files/$(dirname "$f")"
	cp -a "$W/new/$f" "$P/files/$f"
	# kind, new sum, the sum the phone's image had ("-": no such file), path
	printf '%s\t%s\t%s\t%s\n' "$kind" "$new" "$(sum "$R/$f")" "$f" >> "$P/files.list"
done
# the packages an image has; the phone installs the ones it lacks
sed 's/#.*//' os/packages/common | tr -s ' \t' '\n' | sed '/^$/d' | LC_ALL=C sort -u > "$P/packages"
echo "$REV" > "$P/version"
tr -d ' \n' < VERSION > "$P/ztos-version"
install -m755 "$TOP/devices/samsung-crownqltechn/update/note9-ztos-update" "$P/note9-ztos-update"
( cd "$P" && sha256sum files.list packages version ztos-version note9-ztos-update > SHA256SUMS )
OUT=$TOP/out/note9-ztos-update-$REV.tar
tar -C "$W/package" --owner=0 --group=0 -cf "$OUT" note9-ztos-update
echo "$OUT: $(wc -l < "$P/files.list") files, $(du -h "$OUT" | cut -f1)"
( cd "$W/old" && find . \( -type f -o -type l \) -printf '%P\n' ) | while IFS= read -r f; do
	[ -e "$W/new/$f" ] || [ -L "$W/new/$f" ] || echo "  no longer in ztOS, left alone on the phone: /$f"
done
