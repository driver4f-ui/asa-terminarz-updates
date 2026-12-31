"""Assemble an indexed stream from the already verified per-user installer."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zlib

def build(root, out, version):
    entries = []
    with (out / "asa-files.bin").open("wb") as stream:
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(root).as_posix()
            if not (name.startswith("_internal/") or name in {
                    "ASA-Terminarz-Windows.exe", "CO_NOWEGO.txt", "O_PROGRAMIE.txt"}):
                continue
            data = path.read_bytes()
            packed = zlib.compress(data, 6)
            assert zlib.decompress(packed) == data
            entries.append(dict(name=name, size=len(data), offset=stream.tell(),
                                length=len(packed), sha256=hashlib.sha256(data).hexdigest()))
            stream.write(packed)
    assert {"ASA-Terminarz-Windows.exe", "_internal/python311.dll", "CO_NOWEGO.txt"} <= {e["name"] for e in entries}
    (out / "asa-files.json").write_text(json.dumps(dict(version=version, files=entries)), encoding="utf-8")
    print("Indexed", len(entries), "files for", version)

if __name__ == "__main__":
    v = os.environ["VERSION"]
    out = Path("release")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "Terminarz"
        subprocess.run([str((out / f"ASA-Terminarz-Setup-v{v}.exe").resolve()),
                        "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={root}"],
                       check=True, timeout=180)
        build(root, out, v)
        Path("release-notes.txt").write_text((root / "CO_NOWEGO.txt").read_text(
            encoding="utf-8-sig"), encoding="utf-8")
