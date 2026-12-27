#!/usr/bin/python3
"""U-Boot's own logo, without its round background, as C for the start menu:
make-logo.py u-boot_logo.svg > logo.h"""
import re, subprocess, sys
SIZE = 300
svg = re.sub(r"<circle\b[^>]*path835[^>]*/>", "", open(sys.argv[1], encoding="utf-8").read(), count=1, flags=re.S)
png = subprocess.run(["rsvg-convert", "-w", str(SIZE), "-h", str(SIZE), "-b", "black"], input=svg.encode(), stdout=subprocess.PIPE, check=True).stdout
raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "png_pipe", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=png, stdout=subprocess.PIPE, check=True).stdout
px = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]
rows = [px[i * SIZE:(i + 1) * SIZE] for i in range(SIZE)]
lit = lambda p: max(p) > 8
ys = [y for y, r in enumerate(rows) if any(map(lit, r))]
xs = [x for x in range(SIZE) if any(lit(r[x]) for r in rows)]
rows = [r[xs[0]:xs[-1] + 1] for r in rows[ys[0]:ys[-1] + 1]]
# the plain colours, and steps from each towards black for soft edges
count = {}
for r in rows:
    for p in r:
        count[p] = count.get(p, 0) + 1
main = [c for c, _ in sorted(count.items(), key=lambda i: -i[1]) if lit(c)][:2]
pal = [(0, 0, 0)] + [tuple(v * s // 4 for v in c) for c in main for s in (4, 3, 2, 1)]
near = {c: min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, pal[i]))) for c in count}
flat = [near[p] for r in rows for p in r]
runs = []
for v in flat:
    if runs and runs[-1][1] == v and runs[-1][0] < 255:
        runs[-1][0] += 1
    else:
        runs.append([1, v])
print("/* SPDX-License-Identifier: CC-BY-SA-4.0 */")
print("/* U-Boot logo by Heinrich Schuchardt, background removed; made by dualboot/make-logo.py */")
print(f"#define LOGO_W {len(rows[0])}\n#define LOGO_H {len(rows)}")
print("static const u32 logo_colours[] = {", ", ".join("0xff%02x%02x%02x" % c for c in pal), "};")
print("/* how many dots, which colour */\nstatic const u8 logo_runs[] = {")
b = [str(x) for r in runs for x in r]
for i in range(0, len(b), 24):
    print("\t" + ",".join(b[i:i + 24]) + ",")
print("};")
