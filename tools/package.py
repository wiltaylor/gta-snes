"""Create portable project and static-site archives, without local saves or build tools."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build"


def files(directory):
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix not in (".pyc", ".srm", ".sav", ".mss")
    )


def archive(filename, content, base, prefix=""):
    dest = OUTPUT / filename
    with ZipFile(dest, "w") as z:
        for path in content:
            name = prefix + path.relative_to(base).as_posix()
            # Use deterministic metadata so two identical builds also zip identically.
            info = ZipInfo(name)
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(dest) as z:
        assert z.testzip() is None
    print(f"{dest.relative_to(ROOT)} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    web = ROOT / "web"
    archive("hotwire-bay-pages.zip", files(web), web)
    project = [
        ROOT / f for f in ("README.md", "justfile", ".gitattributes", ".gitignore", "requirements.txt")
    ]
    for folder in (".github", "art", "docs", "src", "tests", "tools", "web"):
        project.extend(files(ROOT / folder))
    archive("hotwire-bay.zip", project, ROOT, "hotwire-bay/")
