"""Write UTF-8 output and replace complete generated directories safely."""

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .model import InputError

MARKER = ".scholium-output"


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_file(path, text):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise InputError(f"{path}: expected a regular output file")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                encoding="utf-8", newline="\n") as handle:
            temporary = Path(handle.name)
            handle.write(text)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@contextmanager
def generated_directory(path, kind):
    marker = path / MARKER
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise InputError(f"{path}: expected a dedicated output directory")
    if path.exists() and any(path.iterdir()):
        if (marker.is_symlink() or not marker.is_file()
                or marker.read_text(encoding="utf-8") != f"{kind}\n"):
            raise InputError(f"{path}: nonempty directory belongs to a different workflow")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".scholium-", dir=path.parent) as temporary:
        working = Path(temporary) / "new"
        previous = Path(temporary) / "old"
        working.mkdir()
        yield working
        write_text(working / MARKER, f"{kind}\n")
        if path.exists():
            path.rename(previous)
        try:
            working.rename(path)
        except OSError:
            if previous.exists():
                previous.rename(path)
            raise
        if previous.exists():
            shutil.rmtree(previous)
