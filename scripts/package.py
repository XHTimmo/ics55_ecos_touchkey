"""Create deterministic source or internal archives from reviewed allowlists."""

import argparse
import gzip
import hashlib
import io
import os
from pathlib import Path
import tarfile

parser = argparse.ArgumentParser()
parser.add_argument("kind", choices=["source", "internal"])
kind = parser.parse_args().kind
os.chdir(Path(__file__).resolve().parents[1])
os.umask(0o077)
name = "ics55_ecos_touchkey"
version = Path('VERSION').read_text().strip()
archive = Path('dist') / f'{name}-{version}-{kind}.tar.gz'
archive.parent.mkdir(exist_ok=True)
if kind == "source":
    files = Path("scripts/source.files").read_text().splitlines()
else:
    files = [
        line.split("  ", 1)[1]
        for line in Path("internal/MANIFEST.sha256").read_text().splitlines()
        if line.split("  ", 1)[1].startswith("internal/")
    ]
    files.append("internal/MANIFEST.sha256")
if len(files) != len(set(files)):
    raise ValueError("Duplicate manifest entries")


def add(tar, filename, data, executable=False):
    entry = tarfile.TarInfo(f"{name}/{filename}")
    entry.size = len(data)
    entry.mode = 0o755 if executable else 0o644
    entry.mtime = 0
    entry.uid = entry.gid = 0
    tar.addfile(entry, io.BytesIO(data))


with archive.with_suffix(".tmp").open("wb") as raw, gzip.GzipFile(
    filename="", mtime=0, fileobj=raw, mode="wb", compresslevel=6
) as z, tarfile.open(fileobj=z, mode="w|") as tar:
    hashes = []
    for filename in sorted(files):
        p = Path(filename)
        if (
            p.is_absolute()
            or p.resolve() != Path.cwd() / p
            or not p.is_file()
            or ".." in p.parts
        ):
            raise ValueError(f"Invalid archive path: {p}")
        data = p.read_bytes()
        if kind == "source":
            if p.parts[0] in (
                "internal",
                "build",
                "dist",
                ".git",
                "local.mk",
            ) or p.suffix in (
                ".gds",
                ".def",
                ".spef",
                ".mdl",
                ".lib",
                ".ckt",
                ".so",
                ".vvp",
            ):
                raise ValueError(f"Private file in source manifest: {p}")
            if p.suffix != ".png" and any(
                s in data
                for s in (
                    b"/" + b"home/",
                    b"/" + b"nix/store/",
                    b"/" + b"nfs/",
                    b"\x00",
                )
            ):
                raise ValueError(f"Local path or binary in source manifest: {p}")
        hashes.append(f"{hashlib.sha256(data).hexdigest()}  {p}\n")
        add(tar, filename, data, p.suffix == ".sh")
    add(tar, kind + ".sha256", "".join(hashes).encode())
archive.with_suffix(".tmp").replace(archive)
archive.chmod(0o600)
Path(str(archive) + ".sha256").write_text(
    f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"
)
print(archive, archive.stat().st_size, "bytes", len(files), "files")
