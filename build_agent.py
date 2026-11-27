import shutil
from pathlib import Path

import PyInstaller.__main__


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PACKAGE = DIST / "MrSphereAgent"

def build():
    print("[*] Building the windowless, portable MrSphere Agent...")
    work = ROOT / "build" / "pyinstaller"
    specs = ROOT / "build" / "spec"
    work.mkdir(parents=True, exist_ok=True)
    specs.mkdir(parents=True, exist_ok=True)
    opts = [
        str(ROOT / "main.py"),
        "--onefile",
        "--noconsole",
        "--clean",
        "--noconfirm",
        "--name=MrSphereAgent",
        f"--distpath={DIST}",
        f"--workpath={work}",
        f"--specpath={specs}",
    ]
    PyInstaller.__main__.run(opts)
    PACKAGE.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DIST / "MrSphereAgent.exe", PACKAGE / "MrSphereAgent.exe")
    shutil.copy2(ROOT / ".env.example", PACKAGE / ".env.example")
    shutil.copy2(ROOT / "README.md", PACKAGE / "README.txt")
    shutil.copy2(ROOT / "Start-MrSphereAgent.ps1", PACKAGE / "Start-MrSphereAgent.ps1")
    shutil.copy2(ROOT / "Stop-MrSphereAgent.ps1", PACKAGE / "Stop-MrSphereAgent.ps1")
    print(f"[+] Portable package created at: {PACKAGE}")

if __name__ == "__main__":
    build()
