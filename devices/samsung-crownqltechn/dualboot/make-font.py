#!/usr/bin/python3
"""The start menu's letters, 24x48 dots with 16 steps of grey, from a font
installed on the laptop: make-font.py "Adwaita Mono" > letters.h"""
import sys
import cairo
W, H = 24, 48
name = sys.argv[1]
s = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
c = cairo.Context(s)
c.select_font_face(name)
o = cairo.FontOptions()
o.set_antialias(cairo.ANTIALIAS_GRAY)
o.set_hint_style(cairo.HINT_STYLE_SLIGHT)
c.set_font_options(o)
# the size at which a letter is exactly one cell wide
c.set_font_size(100)
c.set_font_size(100 * W / c.text_extents("m").x_advance)
up, down = c.font_extents()[:2]
base = round((H - up - down) / 2 + up)
print("/* SPDX-License-Identifier: OFL-1.1 */")
print(f"/* {name}, drawn by dualboot/make-font.py: space to ~, two dots a byte */")
print(f"#define LETTER_W {W}\n#define LETTER_H {H}")
print(f"static const u8 letters[{127 - 32}][{W * H // 2}] = {{")
for ch in range(32, 127):
    c.set_operator(cairo.OPERATOR_CLEAR); c.paint(); c.set_operator(cairo.OPERATOR_OVER)
    c.move_to(0, base); c.show_text(chr(ch)); s.flush()
    d, st = s.get_data(), s.get_stride()
    v = [min(15, (d[y * st + x] + 8) // 17) for y in range(H) for x in range(W)]
    print("\t{" + ",".join(str(v[i] << 4 | v[i + 1]) for i in range(0, len(v), 2)) + "},")
print("};")
