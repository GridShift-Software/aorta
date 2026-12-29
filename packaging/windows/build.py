"""Build the x64 Aorta editor and its offline Windows setup executable."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import msi
import runtime
import toolchain


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / ".build"
OUT = ROOT / "dist"
ASSETS = ROOT / "assets"
SETUP = HERE / "setup"
VERSION = re.search(r'version:\s*"([0-9.]+)"', (ROOT / "package.blood").read_text()).group(1)
PF86 = Path(os.environ["ProgramFiles(x86)"])


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def vs_file(pattern):
    vswhere = PF86 / "Microsoft Visual Studio/Installer/vswhere.exe"
    paths = subprocess.check_output([vswhere, "-products", "*", "-find", pattern, "-utf8"],
                                    encoding="utf-8").splitlines()
    if not paths:
        raise RuntimeError(f"Missing Visual Studio component: {pattern}")
    return Path(paths[0])


def compile_setup(output, package=None, product="", capture=False):
    framework = PF86 / "Reference Assemblies/Microsoft/Framework/.NETFramework/v4.8"
    csc = vs_file(r"MSBuild\Current\Bin\Roslyn\csc.exe")
    digest = sha256(package).upper() if package else ""
    metadata = BUILD / ("Screenshots.cs" if capture else "Build.cs")
    metadata.write_text(f"""namespace AortaSetup {{
        static class Build {{
            internal const string Version = "{VERSION}";
            internal const string Product = "{product}";
            internal const string Family = "{msi.UPGRADE_CODE}";
            internal const string Sha256 = "{digest}";
        }}
    }}""", encoding="utf-8")
    refs = ("mscorlib", "System", "System.Core", "System.Xaml", "System.Xml",
            "PresentationCore", "PresentationFramework", "WindowsBase")
    flags = ["/nologo", "/noconfig", "/nostdlib+", "/platform:x64", "/codepage:65001",
             "/target:winexe", "/optimize+", "/deterministic+", "/warnaserror+",
             f"/out:{output}", f"/win32icon:{ASSETS / 'aorta.ico'}", f"/win32manifest:{SETUP / 'app.manifest'}",
             f"/resource:{ASSETS / 'aorta-128.png'},mark.png", f"/resource:{SETUP / 'Theme.xaml'},Theme.xaml"]
    flags.extend(f"/reference:{framework / (name + '.dll')}" for name in refs)
    flags.append("/define:SCREENSHOTS" if capture else f"/resource:{package},Aorta.msi")
    subprocess.run([csc, *flags, metadata, *sorted(SETUP.glob("*.cs"))], check=True)


def stage_editor(stage, test):
    runtime.build(BUILD / "gtk", stage)
    if test:
        env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
        env["PATH"] = str(BUILD / "gtk/bin") + os.pathsep + env["PATH"]
        for command in (["check"], ["lint"], ["test", "--engine", "native"]):
            subprocess.run(["blood", *command], cwd=ROOT, env=env, check=True)
    crt = vs_file(r"VC\Redist\MSVC\*\x64\Microsoft.VC*.CRT\vcruntime140.dll")
    shutil.copyfile(crt, stage / "bin" / crt.name)
    artwork = stage / "bin/assets"
    shutil.copytree(ASSETS / "styles", artwork / "styles")
    for name in ("heart.png", "aorta-128.png", "aorta.ico"):
        shutil.copyfile(ASSETS / name, artwork / name)

    # These flags apply only to the GUI release. Blood's native test harness
    # needs its own console entry point and must not inherit the icon resource.
    resource = BUILD / "aorta.res"
    script = BUILD / "aorta.rc"
    script.write_text('1 ICON "assets/aorta.ico"\n', encoding="ascii")
    subprocess.run(["llvm-rc", "/fo", resource, script], cwd=ROOT, check=True)
    env = dict(os.environ, _LINK_=f'/SUBSYSTEM:WINDOWS /ENTRY:mainCRTStartup "{resource}"')
    program = stage / "bin/aorta.exe"
    subprocess.run(["blood", "build", "--release", "-o", program], cwd=ROOT, env=env, check=True)
    report = subprocess.check_output(["llvm-readobj", "--file-headers", "--coff-resources", program])
    if b"IMAGE_SUBSYSTEM_WINDOWS_GUI" not in report or b"GROUP_ICON" not in report:
        raise RuntimeError("The linker did not embed the Windows GUI entry point and icon")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wix", type=Path, help="Use this WiX 3.14 directory and Blood and LLVM from PATH")
    parser.add_argument("--test", action="store_true", help="Check, lint and run native tests before packaging")
    parser.add_argument("--screenshots", type=Path, help="Render setup pages only, without installing")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    if args.screenshots:
        tool = BUILD / "Screenshots.exe"
        compile_setup(tool, capture=True)
        subprocess.run([tool, args.screenshots.resolve()], check=True)
        return
    wix = args.wix or toolchain.configure(runtime.msvc_tools())
    OUT.mkdir(exist_ok=True)
    package = BUILD / "Aorta.msi"
    with tempfile.TemporaryDirectory(dir=BUILD) as work:
        stage = Path(work)
        stage_editor(stage, args.test)
        product = msi.build(stage, package, VERSION, wix)
    output = OUT / f"Aorta-{VERSION}-windows-x64-setup.exe"
    compile_setup(output, package, product)
    subprocess.run([output, "--verify"], check=True)
    output.with_suffix(".exe.sha256").write_text(f"{sha256(output)}  {output.name}\n", encoding="ascii")
    print(f"Verified {output}")


if __name__ == "__main__":
    main()
