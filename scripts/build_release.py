"""Build the MyLight150 HACS zip and checksums from a release tag."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "custom_components" / "mylight150"
DIST = ROOT / "dist"


def build(tag: str) -> None:
    """Reject version mismatches before producing any release assets."""
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    version = manifest["version"]
    if tag not in (version, f"v{version}") or manifest["domain"] != "mylight150":
        raise SystemExit("Tag or domain does not match the manifest")
    DIST.mkdir(exist_ok=True)
    archive = DIST / "mylight150.zip"
    with zipfile.ZipFile(archive, "w") as output:
        for path in sorted(SOURCE.rglob("*")):
            if path.is_symlink():
                raise SystemExit("Unexpected symlink")
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            info = zipfile.ZipInfo(path.relative_to(SOURCE).as_posix())
            info.external_attr = 0o100644 << 16
            output.writestr(
                info,
                path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (DIST / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1])
