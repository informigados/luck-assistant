"""Generate WinGet manifests for a release's final Windows installer."""
from __future__ import annotations

import argparse
from hashlib import file_digest
from pathlib import Path
import re


IDENTIFIER = "INformigados.LuckAssistant"
REPOSITORY = "https://github.com/informigados/luck-assistant"
SCHEMA = "https://aka.ms/winget-manifest"
MANIFEST_VERSION = "1.6.0"


def generate(installer: Path, output: Path) -> list[Path]:
    match = re.fullmatch(r"Luck-Setup-([0-9]+\.[0-9]+\.[0-9]+)-windows-x64\.exe", installer.name)
    if not match:
        raise ValueError("Expected the standard Windows x64 installer.")
    version = match.group(1)
    with installer.open("rb") as source:
        checksum = file_digest(source, "sha256").hexdigest().upper()
    base = f"PackageIdentifier: {IDENTIFIER}\nPackageVersion: {version}\n"
    entries = {
        ("version", ""): "DefaultLocale: en-US\n",
        ("installer", ".installer"): f"""InstallerType: inno
Scope: user
InstallModes:
- interactive
- silent
- silentWithProgress
UpgradeBehavior: install
AppsAndFeaturesEntries:
- DisplayName: Luck Assistant
  Publisher: INformigados
  ProductCode: "{{4C01C03E-3472-4C62-AF63-3F3DFCD72591}}_is1"
Installers:
- Architecture: x64
  InstallerUrl: {REPOSITORY}/releases/download/v{version}/{installer.name}
  InstallerSha256: {checksum}
""",
        ("defaultLocale", ".locale.en-US"): f"""PackageLocale: en-US
Publisher: INformigados
PublisherUrl: https://github.com/informigados
PublisherSupportUrl: {REPOSITORY}/issues
PackageName: Luck Assistant
PackageUrl: {REPOSITORY}
License: MIT
LicenseUrl: {REPOSITORY}/blob/v{version}/LICENSE
ShortDescription: Desktop assistant for chat, voice, search, and local commands.
Moniker: luck-assistant
Tags:
- assistant
- ollama
- speech
""",
    }
    destination = output / "manifests" / "i" / "INformigados" / "LuckAssistant" / version
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    for (kind, suffix), body in entries.items():
        path = destination / f"{IDENTIFIER}{suffix}.yaml"
        schema_kind = {"version": "version", "installer": "installer", "defaultLocale": "defaultLocale"}[kind]
        path.write_text(f"# yaml-language-server: $schema={SCHEMA}.{schema_kind}.{MANIFEST_VERSION}.schema.json\n\n"
                        f"{base}{body}ManifestType: {kind}\nManifestVersion: {MANIFEST_VERSION}\n",
                        encoding="utf-8")
        paths.append(path)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("installer", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for manifest in generate(args.installer, args.output):
        print(manifest)
