"""Download the pinned Monaco and compile the PyDEI Studio client (flet build windows).

Usage: uv run python scripts/build_client.py [--force] [--pin PATH]
"""

import argparse
import http.client
import io
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

from pydei.editor.client import (
    CLIENT_DIR_NAME,
    MONACO_DIR,
    PACKAGE_DIR,
    MonacoPin,
    fingerprint,
    monaco_installed,
    read_pin,
    verify_integrity,
    workspace_root,
)
from pydei.studio.assets import LOGO_PNG

CLIENT_PROJECT = PACKAGE_DIR / "client"
FLUTTER_DIR = PACKAGE_DIR / "flutter"
CLIENT_ICON = CLIENT_PROJECT / "src" / "assets" / "icon.png"  # flet build's app icon
SKIP_DIRS = {"build", "__pycache__", ".venv"}
FLET_BUILD = [
    "uv", "run", "--no-project",
    "--with", "flet-cli==1.1.4", "--with", "flet==1.1.4", "--with", "flet-desktop==1.1.4",
    "flet", "build", "windows", "--yes", "--no-rich-output",
]  # fmt: skip
PREREQUISITES = (
    "flet build failed. Check the prerequisites: Visual Studio Build Tools with the "
    "'Desktop development with C++' workload, and Windows Developer Mode turned on "
    "(Settings > System > For developers)."
)
IN_USE = "error: {out} is in use. Close the Studio and run this again."
EXTRACT = {"package/LICENSE": "LICENSE", "package/ThirdPartyNotices.txt": "ThirdPartyNotices.txt"}


def install_monaco(pin: MonacoPin, monaco_dir: Path) -> None:
    print(f"Downloading Monaco {pin.version} ...", flush=True)
    with urllib.request.urlopen(pin.tarball, timeout=60) as response:
        data = response.read()
    verify_integrity(data, pin)
    shutil.rmtree(monaco_dir, ignore_errors=True)
    monaco_dir.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        members = []
        for member in tar.getmembers():
            if member.name.startswith("package/min/vs/"):
                member.name = member.name.removeprefix("package/min/")
            elif member.name in EXTRACT:
                member.name = EXTRACT[member.name]
            else:
                continue
            members.append(member)
        tar.extractall(monaco_dir, members=members, filter="data")
    (monaco_dir / "VERSION").write_text(pin.version, encoding="utf-8")  # last: marks it complete


def source_files() -> list[Path]:
    files = []
    for top in (FLUTTER_DIR, CLIENT_PROJECT):
        for path in top.rglob("*"):
            if path.is_file() and not SKIP_DIRS & set(path.relative_to(top).parts):
                files.append(path)
    return files


def write_client_pyproject() -> None:
    template = (CLIENT_PROJECT / "pyproject.toml.in").read_text(encoding="utf-8")
    text = template.replace("{editor_uri}", PACKAGE_DIR.as_uri())
    (CLIENT_PROJECT / "pyproject.toml").write_text(text, encoding="utf-8", newline="\n")


def replace_folder(folder: Path, new: Path | None = None) -> None:
    """Put `new` in the place of `folder`; without it, only check that this is possible.
    Raises OSError, with `folder` still whole, when a program in it is running."""
    old = folder.with_name(f"{folder.name}.old")
    shutil.rmtree(old, ignore_errors=True)
    if folder.exists():
        folder.rename(old)
    if new is None:
        if old.exists():
            old.rename(folder)
        return
    new.rename(folder)
    shutil.rmtree(old, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the PyDEI Studio client.")
    parser.add_argument("--force", action="store_true", help="rebuild even if up to date")
    parser.add_argument("--pin", type=Path, default=PACKAGE_DIR / "monaco.json")
    args = parser.parse_args(argv)

    try:
        pin = read_pin(args.pin)
        if not monaco_installed(MONACO_DIR, pin):
            install_monaco(pin, MONACO_DIR)
    # IntegrityError is a ValueError
    except (ValueError, OSError, http.client.HTTPException, tarfile.TarError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    write_client_pyproject()
    CLIENT_ICON.parent.mkdir(exist_ok=True)
    shutil.copyfile(LOGO_PNG, CLIENT_ICON)  # before the stamp, so a new logo rebuilds
    out = workspace_root() / "build" / CLIENT_DIR_NAME
    stamp = fingerprint(source_files())
    stamp_file = out / ".stamp"
    if (
        not args.force
        and (out / "flet.exe").is_file()
        and stamp_file.is_file()
        and stamp_file.read_text(encoding="utf-8") == stamp
    ):
        print("client up to date")
        return 0

    try:
        replace_folder(out)
    except OSError:
        print(IN_USE.format(out=out), file=sys.stderr)
        return 1
    for stale in ("site-packages", "flutter-packages"):  # flet build reuses old Dart otherwise
        shutil.rmtree(CLIENT_PROJECT / "build" / stale, ignore_errors=True)
    started = time.monotonic()
    if subprocess.run(FLET_BUILD, cwd=CLIENT_PROJECT).returncode != 0:
        print(PREREQUISITES, file=sys.stderr)
        return 1

    new = out.with_name(f"{out.name}.new")
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(CLIENT_PROJECT / "build" / "windows", new)
    (new / "pydei-studio-client.exe").rename(new / "flet.exe")
    (new / ".stamp").write_text(stamp, encoding="utf-8")
    try:
        replace_folder(out, new)
    except OSError:  # opened during the build
        print(IN_USE.format(out=out), file=sys.stderr)
        return 1
    print(f"client built in {time.monotonic() - started:.0f} s: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
