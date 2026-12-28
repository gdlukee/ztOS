#!/usr/bin/python3
"""ztos-note9-charge against a pretend phone. Runs on the laptop."""
import importlib.util, os, sys, tempfile, subprocess, time
from importlib.machinery import SourceFileLoader
here = os.path.dirname(os.path.realpath(__file__))
path = here + "/../overlay/usr/local/sbin/ztos-note9-charge"
root = tempfile.mkdtemp()
os.environ["CHARGE_ROOT"] = root
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_loader("charge", SourceFileLoader("charge", path)); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
bad = 0
def check(what, good):
    global bad; bad += not good; print("PASS" if good else "FAIL", what)
def put(p, v):
    p = root + p; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(str(v))
get = lambda n: int(open(c.CHARGER + n).read())
check("chargers", [c.supply(b) for b in (None, 0, 0x81, 0x82, 0x83, 0xa9, 0x89, 0x91, 0x99)] ==
      [c.COMPUTER, c.COMPUTER, c.COMPUTER, c.SMALL, c.WALL, c.WALL, c.WALL, c.COMPUTER, c.SMALL])
check("temperatures", [c.ceiling(t, None) for t in (25, 40.9, 41, 45, 48, 60, 14.9, 9, 1, -10, None)] ==
      [9999, 9999, 1000, 500, 100, 100, 900, 500, 100, 100, 500])
check("no going back and forth: 41 then 39.5 stays down, 38.9 is free", c.ceiling(39.5, 1000) == 1000 and c.ceiling(38.9, 1000) == 9999)
check("cooling from 48 goes down the steps", c.ceiling(46.5, 100) == 100 and c.ceiling(45.5, 100) == 500)
check("never more than Samsung's", max(x[0] for x in (c.WALL, c.SMALL)) <= 1800 and c.WALL[1] <= 2100 and
      all(c.ceiling(t / 10, None) <= 1400 for t in range(410, 900)) and all(c.ceiling(t / 10, None) <= 950 for t in range(-300, 150)))
put("/sys/class/power_supply/max77705-charger/online", 1); put("/sys/class/power_supply/max77705-charger/constant_charge_current", 100000)
put("/sys/class/power_supply/max77705-charger/input_current_limit", 500000); put("/sys/class/power_supply/max170xx_battery/temp", 250)
put("/dev/kmsg", "6,1,2,-;s9p-max77705-muic 14-0025: BC_STATUS 00 -> a9\n")
def run(s=1.5, **k):
    env = dict(os.environ); p = subprocess.Popen([sys.executable, "-B", "-c", f"import sys,runpy;sys.argv=['x']\nimport time as T;z=T.sleep;T.sleep=lambda s:z(.1)\nrunpy.run_path({path!r},run_name='__main__')"], env=env, stdout=subprocess.PIPE, text=True)
    return p
p = run(); time.sleep(1); check("kernel without the thermistor: 500 mA at most", get("constant_charge_current") == 500000)
put("/sys/bus/iio/devices/iio:device0/in_temp_batt_therm_input", 25000); time.sleep(.6)
check("wall charger, 25 degrees", (get("input_current_limit"), get("constant_charge_current")) == (1500000, 1500000))
put("/sys/class/power_supply/max77705-charger/input_current_limit", 900000); time.sleep(.5); check("a weak charger's lower limit is left alone", get("input_current_limit") == 900000)
put("/sys/class/power_supply/max170xx_battery/temp", 455); time.sleep(.5); check("45.5 degrees: 500 mA", get("constant_charge_current") == 500000)
put("/sys/class/power_supply/max170xx_battery/temp", 500); time.sleep(.5); check("50 degrees: less in than the phone uses", (get("input_current_limit"), get("constant_charge_current")) == (100000, 100000))
put("/sys/class/power_supply/max170xx_battery/temp", "x"); time.sleep(.5); check("no answer: 500 mA", get("constant_charge_current") == 500000)
put("/sys/class/power_supply/max170xx_battery/temp", 250); put("/sys/class/power_supply/max77705-charger/online", 0); time.sleep(.5)
put("/sys/class/power_supply/max77705-charger/constant_charge_current", 100000); time.sleep(.5); check("unplugged: nothing is set", get("constant_charge_current") == 100000)
put("/sys/class/power_supply/max77705-charger/online", 1); time.sleep(.5); check("plugged in again: set again", get("constant_charge_current") == 1500000)
check("still running", p.poll() is None); p.kill()
sys.exit(bool(bad))
