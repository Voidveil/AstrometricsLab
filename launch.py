"""Local cross-platform launcher. Keep dependencies off removable project drives."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv
import webbrowser
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
url = "http://127.0.0.1:8517/"


def main():
    try:
        with urlopen(url + "_stcore/health", timeout=1) as response:
            if response.read().strip() == b"ok":
                webbrowser.open(url)
                return
    except OSError:
        pass
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or newer, or open AstrometricsLab.html.")
    home = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share")
    env = home / "AstrometricsLab" / f"python-{sys.version_info.major}.{sys.version_info.minor}"
    python = env / ("Scripts/python.exe" if os.name=="nt" else "bin/python")
    marker = env / "installed.txt"
    version = hashlib.sha256(Path("requirements.txt").read_bytes()).hexdigest()
    if not python.is_file() or not marker.exists() or marker.read_text() != version:
        print("Installing Astrometrics Lab dependencies in", env, flush=True)
        venv.create(env, with_pip=True)
        subprocess.run([str(python), "-m","pip","install","-r","requirements.txt"],check=True)
        marker.write_text(version)
    subprocess.run([str(python),"-m","streamlit","run","app.py","--server.port","8517",
                    "--server.address","127.0.0.1","--server.headless","false",
                    "--browser.gatherUsageStats","false","--theme.base","dark"],check=True)


if __name__=="__main__":
    main()
