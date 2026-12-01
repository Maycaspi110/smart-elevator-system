"""Builds esp32/wokwi_main.py: the algorithm and the demo in ONE file.

The online simulator (wokwi.com) is easiest with a single file: paste it as main.py.
Run this again after changing the algorithm:   python esp32/make_wokwi_file.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = [ROOT / "simulator" / "motion.py", ROOT / "simulator" / "route_planner.py",
         ROOT / "simulator" / "allocation.py", ROOT / "esp32" / "node.py", ROOT / "esp32" / "demo.py"]
OWN_MODULES = ("motion", "route_planner", "allocation", "node")


def main():
    out = ['"""ONE FILE for wokwi.com (ESP32, MicroPython): the algorithm and a demo. Made by make_wokwi_file.py."""']
    for path in PARTS:
        out.append("\n# ===== %s =====" % path.name)
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("from ") and line.split()[1] in OWN_MODULES:
                continue     # everything is in this one file now
            out.append(line)
    target = ROOT / "esp32" / "wokwi_main.py"
    target.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Wrote", target)


if __name__ == "__main__":
    main()
