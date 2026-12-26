#!/bin/bash
# Build an update package for a Note9 that already runs ztOS, on the laptop.
# Nothing is sent to the phone.
#
#   devices/samsung-crownqltechn/update/build-update.sh [--base COMMIT]
#       -> out/note9-ztos-update-<commit>.tar
#
# The shell is built twice, from the commit the phone's system was made from
# (--base) and from HEAD, against that system's own libraries. Only what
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

# stage COMMIT OUT: what a system built from COMMIT would have in these places,
# laid down in the installer's order (shell, common files, this phone's files)
stage() {
	local rev=$1 out=$2 src=$2.src
	echo "building $rev (log: $out.log)"
	rm -rf "$src"; mkdir -p "$src" "$out"
	# (before the Note9 had a folder, its image was made with the S9's)
	local dev=devices/samsung-crownqltechn
	git cat-file -e "$rev:$dev" 2>/dev/null || dev=devices/samsung-starqltechn
	git archive "$rev" ztmetro ial os rootfs $dev VERSION | tar -x -C "$src"
	sed -i -E 's#(^|[[:space:]])/(usr|etc)/#\1$(DESTDIR)/\2/#g' "$src/ztmetro/Makefile"
	( cd "$src/ztmetro" && PATH=$W/bin:$PATH make -j"$(( ($(nproc) + 1) / 2 ))" CC=xcc CXX="xcc --driver-mode=g++" CFLAGS=-O2 \
		HOST_MACHINE=b700 HOST_ELF=b700 ZTMETRO_COMMIT="$(git -C "$TOP" rev-parse --short "$rev")" \
		DESTDIR="$out" install install-browser ) > "$out.log" 2>&1 ||
		{ tail -20 "$out.log" >&2; echo "$rev did not build" >&2; exit 1; }
	cp -a "$src/os/overlay/." "$src/rootfs/overlay/." "$src/$dev/overlay/." "$out/"
	local v; v=$(tr -d ' \n' < "$src/VERSION")
	sed -i -e "s/^PRETTY_NAME=.*/PRETTY_NAME=\"ztOS $v\"/" -e "s/^VERSION=.*/VERSION=\"$v\"/" \
		-e "s/^VERSION_ID=.*/VERSION_ID=\"$v\"/" -e "s/^BUILD_ID=.*/BUILD_ID=\"${v#*-}\"/" "$out/etc/os-release"
	# /etc/os-release is a link to this one, as in every Arch system
	mkdir -p "$out/usr/lib"; mv "$out/etc/os-release" "$out/usr/lib/os-release"
}
stage "$BASE" "$W/old" & old=$!
stage HEAD "$W/new" & new=$!
wait $old || exit 1
wait $new || exit 1

# Not in this package:
#  zrn-crash*           a restart policy for every service, untried here
#  rotation.conf        for the Exynos S9's sensor daemon
SKIP='zrn-crash|^etc/ztoscsf/rotation\.conf$'

P=$W/package/note9-ztos-update
mkdir -p "$P/files"
sum() { if [ -L "$1" ]; then echo "link:$(readlink "$1")"; elif [ -f "$1" ]; then sha256sum < "$1" | cut -d' ' -f1; else echo -; fi; }
( cd "$W/new" && find . \( -type f -o -type l \) -printf '%P\n' | LC_ALL=C sort ) | while IFS= read -r f; do
	[[ $f =~ $SKIP ]] && continue
	new=$(sum "$W/new/$f")
	[ "$new" = "$(sum "$W/old/$f")" ] && continue
	kind=text
	[ -L "$W/new/$f" ] || [ "$(head -c4 "$W/new/$f" | od -An -tx1 | tr -d ' ')" != 7f454c46 ] || kind=elf
	mkdir -p "$P/files/$(dirname "$f")"
	cp -a "$W/new/$f" "$P/files/$f"
	# kind, new sum, the sum the phone's image had ("-": no such file), path
	printf '%s\t%s\t%s\t%s\n' "$kind" "$new" "$(sum "$R/$f")" "$f" >> "$P/files.list"
done
echo "$REV" > "$P/version"
tr -d ' \n' < VERSION > "$P/ztos-version"
install -m755 "$TOP/devices/samsung-crownqltechn/update/note9-ztos-update" "$P/note9-ztos-update"
( cd "$P" && sha256sum files.list version ztos-version note9-ztos-update > SHA256SUMS )
OUT=$TOP/out/note9-ztos-update-$REV.tar
tar -C "$W/package" --owner=0 --group=0 -cf "$OUT" note9-ztos-update
echo "$OUT: $(wc -l < "$P/files.list") files, $(du -h "$OUT" | cut -f1)"
( cd "$W/old" && find . \( -type f -o -type l \) -printf '%P\n' ) | while IFS= read -r f; do
	[ -e "$W/new/$f" ] || [ -L "$W/new/$f" ] || echo "  no longer in ztOS, left alone on the phone: /$f"
done
