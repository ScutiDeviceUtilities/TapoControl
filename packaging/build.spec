# PyInstaller spec: windowed one-folder build, wrapped into an installer by installer.iss.
# Build with: pyinstaller packaging/build.spec (from project root)
import os

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

# kasa and keyring load device/backend modules dynamically, so list them explicitly.
hidden = collect_submodules("kasa") + collect_submodules("tapo") + collect_submodules("keyring.backends") + collect_submodules("win32ctypes")

# build.ps1 makes the pages first; without them the window stays empty.
pages = os.path.join(SPECPATH, "..", "frontend", "dist")
if not os.path.isfile(os.path.join(pages, "index.html")):
    raise SystemExit("frontend/dist is missing. Run: pnpm build (in frontend)")

a = Analysis(
    ["../run.py"],
    pathex=[os.path.join(SPECPATH, "..", "src")],  # relative pathex resolves from the cwd, not the spec
    datas=[(pages, "frontend/dist"), ("../pyproject.toml", ".")] + copy_metadata("mcp"),
    hiddenimports=hidden,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="TapoControl",
    debug=False,
    upx=False,
    console=False,
    icon=os.path.join(SPECPATH, "TapoControl.ico"),
)

coll = COLLECT(exe, a.binaries, a.datas, name="TapoControl", upx=False)
