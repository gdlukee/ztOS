#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""The battery's real temperature.

The MAX77705's gauge does not measure it: the phone has to tell it. The
bootloader does so once, and that number then stayed for as long as the
phone was on. The thermistor is on the PM8998's GPIO3 input (ADC channel
0x54, 100k pull-up), as the stock N9600ZHU9FVH2 device tree says
(battery,adc_channels, "adc-temp"); Samsung's temp_table_adc agrees with
the 100k table mainline has to within a degree from -10 to 50.

  qcom-spmi-adc5     knows the channel on this PMIC
  max17042_battery   reads it whenever the temperature is asked for, and
                     tells the gauge, as Samsung's max77705_fg_write_temp
  the device tree    joins the two

No new types or functions on purpose: the kernel's BTF stays the same to the
byte, so the modules already on a phone still load. That is why the function
is kept inline, and the two IIO calls are declared by hand: their header would
bring struct iio_channel in earlier and move every type after it.
Every edit asserts its anchor. Takes the kernel source directory.
"""
import sys
from pathlib import Path

src = Path(sys.argv[1])


def edit(name, *pairs):
    p = src / name
    s = p.read_text()
    if "ztOS: battery temperature" in s:
        print(f"{p.name}: already patched")
        return
    for old, new in pairs:
        assert s.count(old) == 1, f"{p.name}: {old!r} found {s.count(old)} times"
        s = s.replace(old, new)
    p.write_text(s)
    print(f"{p.name}: battery temperature")


s = (src / "drivers/iio/adc/qcom-spmi-adc5.c").read_text()
at = s.index("adc5_chans_rev2[ADC5_MAX_CHANNEL] = {")
end = s.index("\n};\n", at)
block = s[at:end + 4]
edit("drivers/iio/adc/qcom-spmi-adc5.c", (block, block[:-3] +
     "\t/* ztOS: battery temperature */\n"
     "\t[ADC5_GPIO3_100K_PU]\t= ADC5_CHAN_TEMP(\"gpio3_100k_pu\", 0,\n"
     "\t\t\t\t\tSCALE_HW_CALIB_THERM_100K_PULLUP)\n};\n"))

edit("drivers/power/supply/max17042_battery.c",
     ("#include <linux/i2c.h>\n", "#include <linux/i2c.h>\n"
      "\n/* (linux/iio/consumer.h's, without its types: see patch-battery-temp.py) */\n"
      "void *iio_channel_get(struct device *dev, const char *consumer_channel);\n"
      "int iio_read_channel_processed(void *chan, int *val);\n\n"),
     ("static int max17042_get_temperature(", "static __always_inline int max17042_get_temperature("),
     ("\tint ret;\n\tu32 data;\n\tstruct regmap *map = chip->regmap;\n\n\tret = regmap_read(map, MAX17042_TEMP, &data);\n",
      """	/* ztOS: battery temperature. The thermistor the device tree names
	 * ("temp"), when it does: this gauge only repeats what it was told */
	static void *therm;
	int ret;
	u32 data;
	struct regmap *map = chip->regmap;

	if (!therm) {
		therm = iio_channel_get(chip->dev, "temp");
		if (PTR_ERR_OR_ZERO(therm) == -EPROBE_DEFER) {
			therm = NULL;
			return -EAGAIN;
		}
	}
	if (!IS_ERR(therm)) {
		int milli;

		ret = iio_read_channel_processed(therm, &milli);
		if (ret < 0)
			return ret;
		regmap_write(map, MAX17042_TEMP, (u16)(milli * 32 / 125));
		*temp = milli / 100;
		return 0;
	}

	ret = regmap_read(map, MAX17042_TEMP, &data);
"""))

edit("arch/arm64/boot/dts/qcom/sdm845-samsung-crownqltechn.dts",
     ('\t\tcompatible = "maxim,max77705-battery";\n',
      '\t\tcompatible = "maxim,max77705-battery";\n'
      '\t\t/* ztOS: battery temperature */\n'
      '\t\tio-channels = <&pm8998_adc 0x54>;\n\t\tio-channel-names = "temp";\n'),
     ("&slpi_mem {\n", """&pm8998_adc {
	/* the battery's thermistor (stock: battery,adc_channels "adc-temp") */
	channel@54 {
		reg = <0x54>;
		label = "batt_therm";
		qcom,ratiometric;
		qcom,hw-settle-time = <200>;
		qcom,pre-scaling = <1 1>;
	};

	/* the charger chip's (stock: "adc-chg-temp") */
	channel@50 {
		reg = <0x50>;
		label = "chg_therm";
		qcom,ratiometric;
		qcom,hw-settle-time = <200>;
		qcom,pre-scaling = <1 1>;
	};
};

&slpi_mem {
"""))
