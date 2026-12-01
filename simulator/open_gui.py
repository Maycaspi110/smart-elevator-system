"""Opens the GUI in the default web browser. Runs the simulation first if there is no data yet."""
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "gui" / "index.html"
DATA = ROOT / "gui" / "data.js"


def main():
    if not DATA.exists():
        print("No data yet, running the simulation (about 20 seconds)...")
        subprocess.run([sys.executable, str(ROOT / "simulator" / "simulation.py")], check=True)
    if webbrowser.open(PAGE.as_uri()):
        print("Opened", PAGE)
    else:
        print("Could not open a browser. Open this address in your browser:")
        print(PAGE.as_uri())


if __name__ == "__main__":
    main()
