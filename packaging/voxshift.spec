# PyInstaller spec: one folder, two executables sharing one runtime.
#   VoxShift.exe      windowed desktop app
#   voxshift-cli.exe  console tools (convert / live / cable / voices)
# Build with:  python packaging/build.py
import os
import re

from PyInstaller.utils.hooks import collect_dynamic_libs
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
ICON = os.path.join(ROOT, "voxshift", "assets", "voxshift.ico")

_ns = {}
with open(os.path.join(ROOT, "voxshift", "__init__.py"), encoding="utf-8") as _f:
    exec(_f.read(), _ns)
VERSION = _ns["__version__"]


def version_info(description, filename):
    """Windows version resource. Code signing (SignPath) requires the product name and version on signed files."""
    nums = tuple(([int(n) for n in re.findall(r"\d+", VERSION)] + [0, 0, 0, 0])[:4])
    strings = [("CompanyName", "VoxShift"), ("FileDescription", description), ("FileVersion", VERSION),
               ("InternalName", filename[:-4]), ("LegalCopyright", "GPL-3.0, VoxShift contributors"),
               ("OriginalFilename", filename), ("ProductName", "VoxShift"), ("ProductVersion", VERSION)]
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=nums, prodvers=nums, mask=0x3F, flags=0x0, OS=0x40004, fileType=0x1,
                          subtype=0x0, date=(0, 0)),
        kids=[StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in strings])]),
              VarFileInfo([VarStruct("Translation", [1033, 1200])])])


# Dev-only stacks: the standalone app runs AI voices through ONNX Runtime + numpy.
EXCLUDES = [
    "torch", "torchaudio", "torchvision", "transformers", "tokenizers", "safetensors", "huggingface_hub",
    "librosa", "numba", "llvmlite", "matplotlib", "onnx", "onnxconverter_common", "onnxruntime.transformers",
    "onnxruntime.quantization", "onnxruntime.tools", "pytest", "IPython", "pandas", "sympy", "networkx",
    "jinja2", "munch", "einops", "yaml", "tqdm", "PyInstaller",
]

a = Analysis(
    [os.path.join(SPECPATH, "entry_gui.py"), os.path.join(SPECPATH, "entry_cli.py")],
    pathex=[ROOT],
    binaries=collect_dynamic_libs("onnxruntime"),  # onnxruntime.dll + DirectML.dll
    datas=[
        (os.path.join(ROOT, "voxshift", "voices", "*.json"), "voxshift/voices"),
        (os.path.join(ROOT, "voxshift", "assets", "*"), "voxshift/assets"),
    ],
    hiddenimports=["pystray._win32", "PIL._tkinter_finder"],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)


def scripts_without(name):
    return [s for s in a.scripts if s[0] != name]


gui = EXE(pyz, scripts_without("entry_cli"), [], exclude_binaries=True, name="VoxShift",
          console=False, icon=ICON, upx=False, version=version_info("VoxShift voice changer", "VoxShift.exe"))
cli = EXE(pyz, scripts_without("entry_gui"), [], exclude_binaries=True, name="voxshift-cli",
          console=True, icon=ICON, upx=False, version=version_info("VoxShift command line", "voxshift-cli.exe"))
coll = COLLECT(gui, cli, a.binaries, a.datas, name="VoxShift", upx=False)
