#!/usr/bin/env python3
"""Pack module/ into a flashable Magisk/KernelSU/APatch zip and write SHA256SUMS."""
from __future__ import annotations

import hashlib
import os
import stat
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "module"
DIST = ROOT / "dist"


def read_version() -> str:
    for line in (MODULE / "module.prop").read_text(encoding="utf-8").splitlines():
        if line.startswith("version="):
            version = line.split("=", 1)[1].strip()
            if version:
                return version
    raise RuntimeError("module/module.prop 缺少 version=")


VERSION = read_version()
ZIP_PATH = DIST / f"et-ssh-{VERSION}.zip"

EXEC_NAMES = {"etsshctl", "customize.sh", "service.sh", "uninstall.sh", "action.sh"}
EXEC_NAMES.add("update-binary")
BIN_NAMES = {"easytier-core", "easytier-cli", "dropbear", "dropbearkey"}


def is_executable(rel: Path) -> bool:
    name = rel.name
    if name in EXEC_NAMES or name in BIN_NAMES:
        return True
    if rel.parts and rel.parts[0] == "bin":
        return True
    return False


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect() -> list[tuple[Path, str, int]]:
    items: list[tuple[Path, str, int]] = []
    for p in sorted(MODULE.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(MODULE)
        # never ship host-only junk
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        # generated on every build; never hash the previous manifest
        if rel.as_posix() == "SHA256SUMS":
            continue
        arc = rel.as_posix()
        mode = 0o755 if is_executable(rel) else 0o644
        items.append((p, arc, mode))
    return items


def build() -> int:
    DIST.mkdir(exist_ok=True)
    items = collect()
    if not items:
        print("module/ 是空的，无法打包", file=sys.stderr)
        return 1

    required = [
        "module.prop",
        "META-INF/com/google/android/update-binary",
        "META-INF/com/google/android/updater-script",
        "customize.sh",
        "service.sh",
        "scripts/etsshctl",
        "webroot/index.html",
        "bin/easytier-core",
        "bin/easytier-cli",
        "bin/dropbear",
        "bin/dropbearkey",
        "system/etc/passwd",
        "system/etc/shells",
        "defaults/easytier.toml",
    ]
    arcs = {a for _, a, _ in items}
    missing = [r for r in required if r not in arcs]
    if missing:
        print("缺少必需文件: " + ", ".join(missing), file=sys.stderr)
        return 1

    manifest_lines: list[str] = []
    for p, arc, mode in items:
        digest = sha256_bytes(p.read_bytes())
        manifest_lines.append(f"{digest}  {arc}")

    # module/SHA256SUMS is generated then included
    manifest_bytes = ("\n".join(manifest_lines) + "\n").encode("utf-8")
    (MODULE / "SHA256SUMS").write_bytes(manifest_bytes)
    if not any(a == "SHA256SUMS" for _, a, _ in items):
        items.append((MODULE / "SHA256SUMS", "SHA256SUMS", 0o644))

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p, arc, mode in sorted(items, key=lambda x: x[1]):
            info = zipfile.ZipInfo(arc, date_time=(2026, 12, 23, 19, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = ((stat.S_IFREG | mode) & 0xFFFF) << 16
            info.create_system = 3  # Unix, so external_attr is honoured
            zf.writestr(info, p.read_bytes())

    zip_digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
    (DIST / "SHA256SUMS").write_text(
        manifest_bytes.decode("utf-8") + f"{zip_digest}  {ZIP_PATH.name}\n",
        encoding="utf-8",
    )
    print(f"built {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")
    print(f"sha256 {zip_digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
