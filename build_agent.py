import PyInstaller.__main__
import sys
import os

def build():
    print("[*] Building MrSphere Agent Executable...")
    
    opts = [
        'main.py',                        # Main entry point file
        '--onefile',                      # Bundle everything into a single binary
        '--name=MrSphereAgent',           # Output binary name
        '--clean',
        '--noconsole',                    # Hides command prompt window (runs silently in background)
    ]

    PyInstaller.__main__.run(opts)
    print("[+] Build complete! Check the /dist folder for MrSphereAgent.exe")

if __name__ == "__main__":
    build()