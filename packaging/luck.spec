import sys
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, copy_metadata

root = Path(SPECPATH).parent
mac = sys.platform == "darwin"
windows = sys.platform == "win32"
icon = str(root / "packaging" / "luck.ico") if windows else None
resources = [(str(root / "luck" / "web"), "luck/web")]
if not windows:
    resources.append((str(root / "LICENSE"), "."))
voice = os.environ.get("LUCK_BUNDLE_WHISPER") == "1"
voice_binaries = collect_dynamic_libs("ctranslate2") if voice else []
if voice:
    resources += collect_data_files("faster_whisper", subdir="assets")
    resources += copy_metadata("faster-whisper", recursive=True)
analysis = Analysis(
    [str(root / "packaging" / "entry.py")],
    pathex=[str(root)],
    datas=resources + collect_data_files("ddgs") + copy_metadata("ddgs", recursive=True),
    binaries=voice_binaries,
    hiddenimports=collect_submodules("ddgs"),
    excludes=[] if voice else ["faster_whisper", "ctranslate2"],
)
archive = PYZ(analysis.pure)
program = EXE(archive, analysis.scripts, [], exclude_binaries=True, name="Luck", console=not mac, icon=icon, upx=False)
programs = [program]
if windows:
    programs.append(EXE(archive, analysis.scripts, [], exclude_binaries=True,
                        name="LuckDesktop", console=False, icon=icon, upx=False))
bundle = COLLECT(*programs, analysis.binaries, analysis.datas, name="Luck", upx=False)
if mac:
    app = BUNDLE(bundle, name="Luck.app", bundle_identifier="app.luck.assistente")
