import hashlib
import io
import json
import os
import re
import stat
import tempfile
import uuid
from contextlib import ExitStack, contextmanager
from pathlib import Path

from PIL import Image, ImageOps

from .domain import Failure

ROOT = Path(".artifacts")
LIMIT = 32 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_input(uri):
    prefix = "input://local/"
    parts = uri.removeprefix(prefix).split("/")
    if (
        not uri.startswith(prefix)
        or len(parts) > 16
        or any(
            x in ("", ".", "..") or re.search(r"[%\\:\x00-\x1f?#]", x) for x in parts
        )
    ):
        raise Failure("ERR_ACCESS")
    with ExitStack() as stack:
        fd = None
        for name in ["inputs", *parts]:
            try:
                fd = os.open(
                    name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
                )
            except OSError:
                raise Failure("ERR_ACCESS") from None
            stack.callback(os.close, fd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise Failure("ERR_ACCESS")
        if info.st_size > LIMIT:
            raise Failure("ERR_LIMIT")
        with os.fdopen(fd, "rb", closefd=False) as file:
            data = file.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise Failure("ERR_LIMIT")
        return data


def decode(data, mask=False):
    try:
        with Image.open(
            io.BytesIO(data),
            formats=["PNG"] if mask else ["PNG", "JPEG", "TIFF", "WEBP"],
        ) as im:
            if (
                max(im.size) > 8192
                or im.width * im.height > 24000000
                or getattr(im, "is_animated", False)
                or getattr(im, "n_frames", 1) != 1
            ):
                raise Failure("ERR_LIMIT")
            if mask and im.mode not in ("1", "L"):
                raise Failure("ERR_INVALID", "mask")
            out = ImageOps.exif_transpose(im).convert("L" if mask else "RGBA")
            out.info.clear()
            return out
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise Failure("ERR_DECODE") from None


@contextmanager
def publish():
    if ROOT.is_symlink():
        raise Failure("ERR_ACCESS")
    ROOT.mkdir(mode=0o700, exist_ok=True)
    key = uuid.uuid4().hex
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp)
        yield path, "diagram://artifacts/" + key + "/"
        path.rename(ROOT / key)


def artifact(uri):
    match = re.fullmatch(
        r"diagram://artifacts/([a-f0-9]{32})/([a-z_]+\.(?:png|mp4|json|vtt))", uri
    )
    if not match:
        raise Failure("ERR_ACCESS")
    folder = ROOT / match[1]
    path = folder / match[2]
    if (
        ROOT.is_symlink()
        or folder.is_symlink()
        or path.is_symlink()
        or not path.is_file()
    ):
        raise Failure("ERR_ACCESS")
    return path


def finish(path, base, metadata):
    files = {p.name: base + p.name for p in path.iterdir()}
    hashes = {}
    for name in files:
        with (path / name).open("rb") as f:
            hashes[name] = hashlib.file_digest(f, "sha256").hexdigest()
    (path / "manifest.json").write_text(
        json.dumps({"schema_version": 1, "hashes": hashes, **metadata}, sort_keys=True)
    )
    return {
        "artifacts": files | {"manifest.json": base + "manifest.json"},
        "warnings": metadata.get("warnings", []),
    }
