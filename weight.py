import sys
sys.stdout.reconfigure(encoding='utf-8')

import platform
import random

_IS_PI = platform.system() == "Linux"

if _IS_PI:
    try:
        from hx711 import HX711
        _hx = HX711(5, 6)
        _hx.set_reading_format("MSB", "MSB")
        _hx.set_reference_unit(92)
        _hx.reset()
        _hx.tare()
        print("[OK] HX711 initialised")

        def get_weight():
            w = _hx.get_weight(5)
            _hx.power_down()
            _hx.power_up()
            return max(0.0, float(w))

    except Exception as e:
        print(f"[WARN] HX711 init failed ({e}), using simulation")

        def get_weight():
            return random.uniform(300, 1200)
else:
    def get_weight():
        w = random.uniform(300, 1200)
        print(f"[SIM] Weight: {w:.1f} g")
        return w