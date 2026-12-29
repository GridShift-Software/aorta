"""Fetch the Windows build tools without changing the user's PATH or SDKs."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile


TOOLS = Path(__file__).resolve().parents[2] / ".build/toolchain"
LLVM = "llvm-mingw-20261215-ucrt-x86_64"
BLOOD = "blood-0.0.25"
WIX = "wix-3.14.1"
ARCHIVES = {
    BLOOD: (
        f"https://github.com/anomalyco/blood/releases/download/v0.0.25/{BLOOD}-windows-x86_64.zip",
        "5a1b0c39c73243f5371d05e60f9f9880255f1d8e3b5069a86c4c77f4bf81b914",
    ),
    LLVM: (
        f"https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/{LLVM}.zip",
        "3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797",
    ),
    WIX: (
        "https://github.com/wixtoolset/wix3/releases/download/wix3141rtm/wix314-binaries.zip",
        "6ac824e1642d6f7277d0ed7ea09411a508f6116ba6fae0aa5f2c7daa2ff43d31",
    ),
}


def install(name):
    url, digest = ARCHIVES[name]
    dest = TOOLS / name
    if dest.is_dir():
        return
    with tempfile.TemporaryDirectory(dir=TOOLS) as work:
        archive = TOOLS / url.rsplit("/", 1)[1]
        if not archive.exists():
            print(f"Downloading {name}", flush=True)
            archive = Path(work) / archive.name
            subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                            "--retry", "3", "--output", archive, url], check=True)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch for {archive.name}")
        unpacked = Path(work) / "unpacked"
        with ZipFile(archive) as bundle:
            bundle.extractall(unpacked)
        if name == LLVM:
            unpacked = unpacked / LLVM
            # LLD chooses the MSVC-compatible driver by its executable name.
            linker = unpacked / "bin/lld-link.exe"
            if not linker.exists():
                shutil.copyfile(unpacked / "bin/ld.lld.exe", linker)
        unpacked.rename(dest)


def configure(msvc):
    TOOLS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(install, ARCHIVES))
    clang = TOOLS / LLVM / "bin"
    os.environ["PATH"] = os.pathsep.join([str(TOOLS / BLOOD / "bin"), str(clang), os.environ["PATH"]])
    os.environ["BLOOD_CC"] = str(clang / "clang-23.exe")
    kits = Path(os.environ["ProgramFiles(x86)"]) / "Windows Kits/10/Lib"
    sdk = max((p for p in kits.glob("10.*") if (p / "um/x64/kernel32.lib").exists()
               and (p / "ucrt/x64/ucrt.lib").exists()), default=None)
    if not sdk:
        raise RuntimeError("Install the Windows SDK with the Visual Studio C++ desktop workload")
    libraries = [msvc.parents[2] / "lib/x64", sdk / "ucrt/x64", sdk / "um/x64"]
    os.environ["LIB"] = os.pathsep.join(map(str, libraries))
    return TOOLS / WIX
