"""Pack the built app folder as an MSIX for the Microsoft Store.

    python packaging/build.py --no-installer     # build/dist/VoxShift first
    python packaging/build_msix.py               # -> build/VoxShift-<version>-store.msix

The Store signs the package itself, so none is needed here; an unsigned MSIX cannot be
installed by double-clicking. The identity comes from Partner Center (Product management >
Product identity) through --identity-name / --publisher / --publisher-display-name or the
environment variables MSIX_IDENTITY_NAME / MSIX_PUBLISHER / MSIX_PUBLISHER_DISPLAY_NAME;
without them a test identity is used, which the Store rejects.

Needs makeappx.exe and makepri.exe from the Windows SDK (found under "Windows Kits", or in
the folder named by WINDOWS_SDK_BIN).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DIST = BUILD / "dist" / "VoxShift"
LAYOUT = BUILD / "msix" / "layout"
# not part of a Store package: the downloaded driver setup, the Inno uninstaller, a bundled model
EXCLUDE = ("vbcable", "models", "unins000.exe", "unins000.dat")
TEST_IDENTITY = {"identity_name": "VoxShiftTest.VoxShift", "publisher": "CN=VoxShiftTest",
                 "publisher_display_name": "VoxShift (test package)"}


def app_version() -> str:
    ns: dict = {}
    exec((ROOT / "voxshift" / "__init__.py").read_text(encoding="utf-8"), ns)
    return ns["__version__"]


def store_version(version: str) -> str:
    """Package version for the Store: four numbers, the first not 0 and the last 0.

    VoxShift's own versions start at 0, so the first number is one higher: 0.3.1 -> 1.3.1.0."""
    nums = ([int(n) for n in re.findall(r"\d+", version)] + [0, 0, 0])[:3]
    return f"{nums[0] + 1}.{nums[1]}.{nums[2]}.0"


def render_manifest(version: str, identity_name: str, publisher: str, publisher_display_name: str) -> str:
    text = (ROOT / "packaging" / "msix" / "AppxManifest.xml").read_text(encoding="utf-8")
    values = {"identity_name": identity_name, "publisher": publisher,
              "publisher_display_name": publisher_display_name, "version": store_version(version)}
    for key, value in values.items():
        text = text.replace("{" + key + "}", escape(value, {'"': "&quot;"}))
    return text


def make_assets(out: Path) -> None:
    """Store logo and tiles from the app icon (transparent, so they follow the user's theme)."""
    from PIL import Image
    icon = Image.open(ROOT / "voxshift" / "assets" / "voxshift.png").convert("RGBA")
    out.mkdir(parents=True, exist_ok=True)

    def canvas(width: int, height: int, size: int, name: str) -> None:
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        scaled = icon.resize((size, size), Image.LANCZOS)
        image.paste(scaled, ((width - size) // 2, (height - size) // 2), scaled)
        image.save(out / name)

    canvas(44, 44, 44, "Square44x44Logo.png")
    canvas(50, 50, 50, "StoreLogo.png")
    canvas(150, 150, 105, "Square150x150Logo.png")
    canvas(310, 150, 100, "Wide310x150Logo.png")
    for n in (16, 24, 32, 48, 256):  # taskbar / Start icons without a tile backplate
        canvas(n, n, n, f"Square44x44Logo.targetsize-{n}_altform-unplated.png")


def sdk_tool(name: str) -> Path:
    folders = [Path(p) for p in (os.environ.get("WINDOWS_SDK_BIN"),) if p]
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if base:
            folders += sorted((Path(base) / "Windows Kits" / "10" / "bin").glob("10.*/x64"), reverse=True)
    for folder in folders:
        if (folder / name).is_file():
            return folder / name
    found = shutil.which(name)
    if found:
        return Path(found)
    sys.exit(f"{name} not found: install the Windows SDK or point WINDOWS_SDK_BIN at its bin\\<version>\\x64 folder")


def main():
    ap = argparse.ArgumentParser()
    for key in TEST_IDENTITY:
        ap.add_argument("--" + key.replace("_", "-"), default=os.environ.get("MSIX_" + key.upper()) or None)
    args = ap.parse_args()
    identity = {k: getattr(args, k) or v for k, v in TEST_IDENTITY.items()}
    if identity == TEST_IDENTITY:
        print("note: no Partner Center identity given, packing with the test identity (not for the Store)")
    if not (DIST / "VoxShift.exe").is_file():
        sys.exit(f"no app in {DIST}: run packaging/build.py --no-installer first")
    version = app_version()

    shutil.rmtree(LAYOUT, ignore_errors=True)
    shutil.copytree(DIST, LAYOUT, ignore=shutil.ignore_patterns(*EXCLUDE))
    make_assets(LAYOUT / "Assets")
    (LAYOUT / "AppxManifest.xml").write_text(render_manifest(version, **identity), encoding="utf-8")

    makepri, makeappx = sdk_tool("makepri.exe"), sdk_tool("makeappx.exe")
    config = LAYOUT.parent / "priconfig.xml"
    subprocess.run([str(makepri), "createconfig", "/cf", str(config), "/dq", "en-US", "/o"], check=True, cwd=LAYOUT)
    subprocess.run([str(makepri), "new", "/pr", ".", "/cf", str(config), "/mn", "AppxManifest.xml",
                    "/of", "resources.pri", "/o"], check=True, cwd=LAYOUT)
    out = BUILD / f"VoxShift-{version}-store.msix"
    subprocess.run([str(makeappx), "pack", "/d", str(LAYOUT), "/p", str(out), "/o"], check=True)
    print(f"{out} ({out.stat().st_size / 2**20:.0f} MB), package version {store_version(version)}, "
          f"identity {identity['identity_name']}")


if __name__ == "__main__":
    main()
