"""Versions and module zips within Mochy's limits.

Limits from the Mochy module wiki ("File structure" and "Publishing on GitHub"). Mochy silently
skips files past the unpack limits, so the build refuses instead.
"""

import json
import zipfile
from datetime import datetime
from pathlib import Path

MAX_MANIFEST_BYTES = 256 * 1024
MAX_ZIP_BYTES = 40 * 1024 * 1024
MAX_UNPACKED_FILE_BYTES = 24 * 1024 * 1024
MAX_UNPACKED_TOTAL_BYTES = 48 * 1024 * 1024
MAX_UNPACKED_FILES = 200

FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)
DEV_TAG_FORMAT = "dev.%m%d.%H%M"
ZIP_SUFFIX = ".mochyymodule.zip"


def build_version(release_version: str, release: bool) -> str:
    """[release_version] for a release, else a dev version like 1.0.0-dev.1211.2105 (month, day,
    hour, minute). Mochy shows the manifest version under the module, so a zip on the phone can be
    matched to what's installed."""
    if release:
        return release_version
    return f"{release_version}-{datetime.now().strftime(DEV_TAG_FORMAT)}"


def write_manifest(manifest: dict, destination: Path) -> None:
    """Write manifest.json into [destination], refusing one larger than Mochy reads."""
    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    if len(manifest_bytes) > MAX_MANIFEST_BYTES:
        raise ValueError(f"manifest is {len(manifest_bytes)} bytes, Mochy reads at most {MAX_MANIFEST_BYTES}")
    (destination / "manifest.json").write_bytes(manifest_bytes)


def check_unpack_limits(files: list[Path]) -> None:
    oversized = [
        f"{path.name} ({path.stat().st_size} bytes)" for path in files if path.stat().st_size > MAX_UNPACKED_FILE_BYTES
    ]
    if oversized:
        raise ValueError(f"over Mochy's {MAX_UNPACKED_FILE_BYTES} byte per-file limit: {oversized}")
    total_bytes = sum(path.stat().st_size for path in files)
    if total_bytes > MAX_UNPACKED_TOTAL_BYTES:
        raise ValueError(f"module unpacks to {total_bytes} bytes, Mochy unpacks at most {MAX_UNPACKED_TOTAL_BYTES}")
    if len(files) > MAX_UNPACKED_FILES:
        raise ValueError(f"module has {len(files)} files, Mochy unpacks at most {MAX_UNPACKED_FILES}")


def write_zip(source: Path, zip_path: Path) -> None:
    """Zip [source] with fixed timestamps and sorted entries, so rebuilding unchanged input gives the
    same bytes. Raises ValueError past any of Mochy's size or file count limits, and removes the
    zip it wrote when it is over the zip size limit."""
    files = sorted(p for p in source.rglob("*") if p.is_file())
    check_unpack_limits(files)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            entry = zipfile.ZipInfo(path.relative_to(source).as_posix(), date_time=FIXED_ZIP_TIME)
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, path.read_bytes())
    if zip_path.stat().st_size > MAX_ZIP_BYTES:
        zip_path.unlink()
        raise ValueError(f"{zip_path.name} is over Mochy's {MAX_ZIP_BYTES} byte limit")
