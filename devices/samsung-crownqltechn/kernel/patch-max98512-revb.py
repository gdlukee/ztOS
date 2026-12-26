#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""MAX98512 revision B support for sdm845-mainline's max98512-downstream driver.

The Note9 (crownqltechn) has rev B amplifiers, with most registers at other
addresses. The address map, detection and extra setup follow Samsung's own
driver (techpack/audio/asoc/codecs/max98512.c in the Note9 stock kernel).
Rev A (Galaxy S9) behaves as before. Idempotent; every anchor is asserted.
Takes the kernel source directory as its only argument.
"""
import re
import sys
from pathlib import Path

d = Path(sys.argv[1]) / "sound/soc/codecs/max98512-downstream"
C, H = d / "max98512.c", d / "max98512.h"
c, h = C.read_text(), H.read_text()
if "max98512_remap" in c:
    print("max98512: rev B support already there")
    sys.exit(0)


def once(text, old, new):
    assert text.count(old) == 1, f"anchor not found once: {old!r} ({text.count(old)})"
    return text.replace(old, new)


h = once(h, "struct max98512_priv {\n", "struct max98512_priv {\n\tint revb_l;\n\tint revb_r;\n")

c = once(c, '#include "maxim_dsm.h"\n', '''#include "maxim_dsm.h"

/* Revision B: the same functions at other addresses (Samsung's table) */
#define MAX98512B_R0036_AMP_VOL_CTRL	0x0036
#define MAX98512B_R0037_AMP_DSP_CFG	0x0037
#define MAX98512B_R003B_SPK_GAIN	0x003B
#define MAX98512B_R003F_BOOST_CTRL0	0x003F
#define MAX98512B_R0041_BOOST_CTRL1	0x0041
#define MAX98512B_R0052_BROWNOUT_EN	0x0052
#define MAX98512B_R0500_GLOBAL_SHDN	0x0500
#define MAX98512B_R0501_SOFT_RESET	0x0501
#define MAX98512B_R0600_REV_ID		0x0600

static unsigned int max98512_remap(unsigned int reg, int revb)
{
	if (!revb)
		return reg;

	switch (reg) {
	case 0x0020 ... 0x0028:
		return reg + 3;
	case 0x002B ... 0x004C:
		return reg + 1;
	case 0x004F ... 0x0053:
		return reg + 2;
	case 0x0058 ... 0x005F:
		return reg - 2;
	case 0x0070 ... 0x007F:
		return reg - 18;
	case 0x0080 ... 0x008D:
		return reg - 13;
	case 0x0400:
		return MAX98512B_R0500_GLOBAL_SHDN;
	case 0x0401:
		return MAX98512B_R0501_SOFT_RESET;
	case 0x0402:
		return MAX98512B_R0600_REV_ID;
	default:
		return reg;
	}
}
''')

# every access through the wrappers goes to the right address per amplifier
for name in ("read", "write", "update"):
    start = c.index(f"int max98512_wrapper_{name}(")
    end = c.index("\n}\n", start)
    body = c[start:end]
    body = once(body, "\tint ret = -999;\n",
                "\tunsigned int reg_r = max98512_remap(reg, max98512->revb_r);\n"
                "\tint ret = -999;\n")
    body = once(body, "\tint count = 0;\n",
                "\tint count = 0;\n\n\treg = max98512_remap(reg, max98512->revb_l);\n")
    body, n = re.subn(r"(regmap_r,\s*)reg\b", r"\1reg_r", body)
    assert n == 2, f"wrapper_{name}: {n} right-amp accesses"
    c = c[:start] + body + c[end:]

# the registers up to rev B's revision ID must be reachable
start = c.index("static bool max98512_readable_register(")
end = c.index("\n}", start)
c = c[:start] + '''static bool max98512_readable_register(struct device *dev, unsigned int reg)
{
	return reg <= MAX98512B_R0600_REV_ID;''' + c[end:]
c = once(c, ".max_register = MAX98512_R0402_REV_ID,", ".max_register = MAX98512B_R0600_REV_ID,")

# which revision: rev A has its ID (0x40 and up) at 0x0402, rev B at 0x0600
c = once(c, "\t/* voltage/current slot configuration */\n", '''	{
		unsigned int id_a = 0, id_b = 0;

		max98512_wrapper_read(max98512, MAX98512L, 0x0402, &id_a);
		if (id_a < 0x40) {
			max98512_wrapper_read(max98512, MAX98512L, 0x0600, &id_b);
			max98512->revb_l = id_b >= 0x40;
		}
		dev_info(&i2c->dev, "left: id 0x%02x/0x%02x, rev %c\\n",
			 id_a, id_b, max98512->revb_l ? 'B' : 'A');
		if (max98512->mono_stereo) {
			id_a = 0;
			id_b = 0;
			max98512_wrapper_read(max98512, MAX98512R, 0x0402, &id_a);
			if (id_a < 0x40) {
				max98512_wrapper_read(max98512, MAX98512R, 0x0600, &id_b);
				max98512->revb_r = id_b >= 0x40;
			}
			dev_info(&i2c->dev, "right: id 0x%02x/0x%02x, rev %c\\n",
				 id_a, id_b, max98512->revb_r ? 'B' : 'A');
		}
	}

	/* voltage/current slot configuration */
''')

# rev B's extra setup, after the slot configuration
c = once(c, "\tmax98512_adc_config(max98512);\n", '''	max98512_adc_config(max98512);

	if (max98512->revb_l || max98512->revb_r) {
		static const struct { u16 reg; u8 val; } revb_init[] = {
			{ 0x000A, 0x00 }, { 0x000B, 0x00 }, { 0x0010, 0x00 },
			{ 0x0021, 0x00 }, { 0x0022, 0x22 }, { 0x003B, 0x05 },
			{ 0x005E, 0x00 }, { 0x0081, 0x00 }, { 0x0082, 0x00 },
			{ 0x0083, 0x00 },
		};
		int i;

		for (i = 0; i < ARRAY_SIZE(revb_init); i++)
			max98512_wrapper_write(max98512, MAX98512B,
					       revb_init[i].reg, revb_init[i].val);

		/* boost bypass: automatic */
		pdata->boost_mode = 0;
		max98512_wrapper_write(max98512, MAX98512B,
				       MAX98512_R0087_BOOST_BYPASS_2, 0x00);
	}
	if (max98512->revb_l) {
		max98512_wrapper_write(max98512, MAX98512L, 0x001E, 0x40);
		max98512_wrapper_write(max98512, MAX98512L, 0x001F, 0x03);
	}
	if (max98512->revb_r) {
		max98512_wrapper_write(max98512, MAX98512R, 0x001E, 0x41);
		max98512_wrapper_write(max98512, MAX98512R, 0x001F, 0x03);
	}
''')

# mixer controls that name registers directly (not through the wrappers)
c = once(c, "static const char * const max98512_current_limit_text[] = {",
         '''static SOC_ENUM_SINGLE_DECL(max98512b_boost_voltage,
			    MAX98512B_R003F_BOOST_CTRL0, 0,
			    max98512_boost_voltage_text);

static const char * const max98512_current_limit_text[] = {''')
m = re.search(r"static SOC_ENUM_SINGLE_DECL\(max98512_current_limit,.*?\);\n", c, re.S)
assert m, "current limit enum"
c = c[:m.end()] + '''
static SOC_ENUM_SINGLE_DECL(max98512b_current_limit,
			    MAX98512B_R0041_BOOST_CTRL1, 1,
			    max98512_current_limit_text);
''' + c[m.end():]

m = re.search(r"static const struct snd_kcontrol_new max98512_snd_controls\[\] = \{.*?\n\};\n", c, re.S)
assert m, "controls array"
b = m.group(0)
b = once(b, "max98512_snd_controls[]", "max98512b_snd_controls[]")
for old, new in (("MAX98512_R003A_SPK_GAIN", "MAX98512B_R003B_SPK_GAIN"),
                 ("MAX98512_R0035_AMP_VOL_CTRL", "MAX98512B_R0036_AMP_VOL_CTRL"),
                 ("MAX98512_R0050_BROWNOUT_EN", "MAX98512B_R0052_BROWNOUT_EN"),
                 ("MAX98512_R0036_AMP_DSP_CFG", "MAX98512B_R0037_AMP_DSP_CFG"),
                 ("SOC_ENUM(\"Boost Output Voltage\", max98512_boost_voltage)",
                  "SOC_ENUM(\"Boost Output Voltage\", max98512b_boost_voltage)"),
                 ("SOC_ENUM(\"Current Limit\", max98512_current_limit)",
                  "SOC_ENUM(\"Current Limit\", max98512b_current_limit)")):
    assert old in b, old
    b = b.replace(old, new)
c = c[:m.end()] + "\n" + b + c[m.end():]

m = re.search(r"ret = snd_soc_add_component_controls\(codec,\s*max98512_snd_controls,\s*"
              r"ARRAY_SIZE\(max98512_snd_controls\)\);", c)
assert m, "add controls"
c = c[:m.start()] + '''ret = snd_soc_add_component_controls(codec,
		max98512->revb_l ? max98512b_snd_controls : max98512_snd_controls,
		max98512->revb_l ? ARRAY_SIZE(max98512b_snd_controls) :
				   ARRAY_SIZE(max98512_snd_controls));''' + c[m.end():]

C.write_text(c)
H.write_text(h)
print("max98512: revision B support added")
