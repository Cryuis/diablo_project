"""Build NexodusSetup.exe, the installer that players download.

    python tools/installer/build_installer.py

Needs NSIS (free, https://nsis.sourceforge.io) and Launcher.exe in the project folder.
It is only needed again after Launcher.exe or the pictures change: the installer
downloads the newest game from GitHub by itself.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "NexodusSetup.exe"
GAME_MB = 135  # about how large the download is, for the progress bar


def find_nsis():
    found = shutil.which("makensis")
    if found:
        return found
    for name in ("ProgramFiles(x86)", "ProgramFiles"):
        program = Path(os.environ.get(name, "")) / "NSIS/makensis.exe"
        if program.is_file():
            return str(program)
    raise SystemExit("NSIS is missing. Install it from https://nsis.sourceforge.io and try again.")


def can_make_64_bit(nsis):
    """Some builds of NSIS, such as the one of Linux, can also make 64-bit installers."""
    homes = (Path(nsis).resolve().parent, Path(os.environ.get("NSISDIR", "/usr/share/nsis")))
    return any((home / "Stubs/lzma-amd64-unicode").exists() for home in homes)


def build(launcher=ROOT / "Launcher.exe", out=OUT):
    nsis = find_nsis()
    if not Path(launcher).is_file():
        raise SystemExit("Launcher.exe is missing. Run build_exe.bat first.")
    pictures = sorted((HERE / "pictures").glob("*.png"), key=lambda path: int(path.stem))
    with tempfile.TemporaryDirectory() as folder:
        for picture in pictures:  # NSIS can only show .bmp files
            pygame.image.save(pygame.image.load(str(picture)), str(Path(folder) / f"{picture.stem}.bmp"))
        subprocess.run([
            nsis, "-V2", *(["-DWIN64"] if can_make_64_bit(nsis) else []), f"-DOUT={out}", f"-DLAUNCHER={launcher}", f"-DICON={ROOT / 'assets/launcher/icon.ico'}",
            f"-DPICTURES={folder}", f"-DSLIDES={len(pictures)}", f"-DGAME_MB={GAME_MB}", str(HERE / "nexodus.nsi"),
        ], check=True)
    print(f"Built {out} ({Path(out).stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:3]))
