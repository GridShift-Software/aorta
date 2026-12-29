"""Stage Aorta's relocatable x64 GTK runtime, or collect its matching sources."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile


LOCK = Path(__file__).resolve().with_suffix(".lock")
BUILD = LOCK.parents[2] / ".build"
CACHE = BUILD / "gtk-cache"
REPO = "https://repo.msys2.org/mingw/"
LINK = {
    "gtksourceview-4": "libgtksourceview-4-0.dll",
    "gtk-3": "libgtk-3-0.dll",
    "gdk-3": "libgdk-3-0.dll",
    "gobject-2.0": "libgobject-2.0-0.dll",
    "glib-2.0": "libglib-2.0-0.dll",
    "cairo": "libcairo-2.dll",
}


def download(item):
    name, digest = item
    path = CACHE / name
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        archive = path if path.exists() else Path(temp) / name
        if archive != path:
            repo = "sources/" if name.endswith(".src.tar.zst") else "ucrt64/"
            print(f"Fetching {name}", flush=True)
            subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                            "--retry", "3", "--output", archive, REPO + repo + name], check=True)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch for {name}. Check the download and {CACHE}.")
        if archive != path:
            archive.replace(path)
    return path


def archives(sources=False):
    # runtime.lock contains SHA-256 and filename pairs for each binary and source.
    packages = {}
    for line in LOCK.read_text(encoding="ascii").splitlines():
        digest, name, source_digest, source = line.split()
        if sources:
            packages[source] = source_digest
        else:
            packages[name] = digest
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(download, packages.items()))


def collect_sources(output: Path):
    files = archives(sources=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as bundle:
        bundle.write(LOCK, LOCK.name)
        for path in files:
            bundle.write(path, path.name)


def msvc_tools():
    if shutil.which("dumpbin.exe") and shutil.which("lib.exe"):
        return Path(shutil.which("dumpbin.exe")).parent
    vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    found = subprocess.check_output([
        vswhere, "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "-find", r"VC\Tools\MSVC\*\bin\Hostx64\x64\dumpbin.exe", "-utf8",
    ], encoding="utf-8").splitlines()
    if not found:
        raise RuntimeError("Install Visual Studio C++ x64 build tools")
    return Path(found[0]).parent


def libraries(prefix, dest, imports):
    # MSYS2 distributes GNU import archives. Generate the MSVC import libraries
    # Blood needs directly from the pinned DLLs, then stage their dependencies.
    tools = msvc_tools()

    def dump(flag, path):
        return subprocess.check_output([tools / "dumpbin.exe", "/nologo", flag, path],
                                       encoding="ascii", errors="replace")

    imports.mkdir(parents=True, exist_ok=True)
    for name, dll in LINK.items():
        output = dump("/exports", prefix / "bin" / dll)
        exports = re.findall(r"^ +\d+ +[0-9A-F]+ +[0-9A-F]+ +(\w+)", output, re.M)
        if not exports:
            raise ValueError(f"No DLL exports found in {dll}")
        definition = prefix / f"{name}.def"
        definition.write_text(f"LIBRARY {dll}\nEXPORTS\n" + "\n".join(exports) + "\n", encoding="ascii")
        subprocess.run([tools / "lib.exe", "/nologo", "/machine:x64", f"/def:{definition}",
                        f"/out:{prefix / name}.lib"], check=True, stdout=subprocess.DEVNULL)
        shutil.copyfile(prefix / f"{name}.lib", imports / f"{name}.lib")

    pending = {Path("bin") / dll for dll in LINK.values()}
    pending.add(Path("lib/gdk-pixbuf-2.0/2.10.0/loaders/libpixbufloader-png.dll"))
    copied = set()
    while pending:
        path = pending.pop()
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(prefix / path, dest / path)
        copied.add(path)
        dependencies = dump("/dependents", prefix / path)
        for name in re.findall(r"^ +([^\s]+\.dll)$", dependencies, re.M | re.I):
            dep = Path("bin") / name
            if (prefix / dep).is_file():
                if dep not in copied:
                    pending.add(dep)
            elif not name.startswith("api-ms-") and not (Path(os.environ["SystemRoot"]) / "System32" / name).is_file():
                raise FileNotFoundError(f"Missing dependency {name} of {path}")


def build(destination: Path = BUILD / "gtk", stage: Path | None = None):
    """Update local link inputs and optionally stage the verified runtime for release."""
    files = archives()
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        prefix = Path(temp) / "ucrt64"
        dest = Path(temp) / "runtime"
        for file in files:
            subprocess.run(["tar.exe", "-xf", file, "-C", temp, "ucrt64"], check=True)
        libraries(prefix, dest, destination / "lib")
        for directory in ("etc/fonts", "share/gtksourceview-4", "share/libthai", "share/licenses"):
            shutil.copytree(prefix / directory, dest / directory, dirs_exist_ok=True)
        # GTK embeds the symbolic icons used by Aorta's controls. Include the
        # fallback theme index so icon lookups also work on a clean account.
        index = Path("share/icons/hicolor/index.theme")
        (dest / index).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(prefix / index, dest / index)
        shutil.copyfile(LOCK, dest / "share/licenses/runtime.lock")
        shutil.copyfile(LOCK.with_name("runtime-credits.txt"), dest / "share/licenses/CREDITS.txt")
        schemas = Path("share/glib-2.0/schemas")
        (dest / schemas).mkdir(parents=True, exist_ok=True)
        subprocess.run([prefix / "bin/glib-compile-schemas.exe", "--strict",
                        "--targetdir", dest / schemas, prefix / schemas], check=True)

        # Invoking the query tool without absolute loader arguments emits
        # paths relative to the installed prefix. Drop the host path comment.
        tool = dest / "bin/gdk-pixbuf-query-loaders.exe"
        shutil.copyfile(prefix / "bin" / tool.name, tool)
        result = subprocess.check_output([tool])
        tool.unlink()
        cache = b"\n".join(line for line in result.splitlines() if not line.startswith(b"#"))
        if not cache.startswith(b'"lib\\\\') or b'"png"' not in cache:
            raise RuntimeError("Could not create a relocatable GdkPixbuf PNG loader cache")
        (dest / "lib/gdk-pixbuf-2.0/2.10.0/loaders.cache").write_bytes(cache + b"\n")
        shutil.copytree(dest, destination, dirs_exist_ok=True)
        if stage is not None:
            # Keep local test executables, stale DLLs and link libraries out of setup.
            shutil.copytree(dest, stage, dirs_exist_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, metavar="ZIP", help="Collect source archives instead of binaries")
    args = parser.parse_args()
    if args.sources:
        collect_sources(args.sources)
    else:
        build()
