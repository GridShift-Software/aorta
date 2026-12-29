"""Package a staged Aorta directory into an offline, per-user x64 MSI with WiX 3.14."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import uuid
from xml.etree import ElementTree as xml


UPGRADE_CODE = "{8B8E84F1-56D8-4BF9-B5A9-12F1221556C3}"
SOURCE = Path(__file__).with_name("Aorta.wxs").resolve()


def guid(label):
    return str(uuid.uuid5(uuid.UUID(UPGRADE_CODE), label)).upper()


def payload(stage, output, version):
    """Create stable MSI component identities and a product code tied to the file set."""
    root = xml.Element("Wix", xmlns="http://schemas.microsoft.com/wix/2006/wi")
    fragment = xml.SubElement(root, "Fragment")
    group = xml.SubElement(fragment, "ComponentGroup", Id="Payload")
    directories = {Path("."): xml.SubElement(fragment, "DirectoryRef", Id="AortaRoot")}
    identity = hashlib.sha256()

    def directory(path):
        if path not in directories:
            key = guid("directory/" + path.as_posix().casefold()).replace("-", "")
            directories[path] = xml.SubElement(directory(path.parent), "Directory",
                                                Id="D" + key, Name=path.name)
        return directories[path]

    for source in sorted(stage.rglob("*")):
        if source.is_symlink() or source.is_junction():
            raise ValueError(f"Cannot package a link: {source}")
        if not source.is_file():
            continue
        path = source.relative_to(stage)
        relative = path.as_posix()
        identity.update(relative.encode("utf-8") + b"\0")
        with source.open("rb") as stream:
            identity.update(hashlib.file_digest(stream, "sha256").digest())
        component_id = guid("file/" + relative.casefold())
        key = component_id.replace("-", "")
        xml.SubElement(group, "ComponentRef", Id="C" + key)
        component = xml.SubElement(directory(path.parent), "Component", Id="C" + key,
                                   Guid=component_id, Win64="yes")
        # Windows Installer requires an HKCU key path for per-user components.
        xml.SubElement(component, "RegistryValue", Root="HKCU",
                       Key=r"Software\GridShift-Software\Aorta\Installer\Files",
                       Name=key, Type="string", Value="[ProductCode]", KeyPath="yes")
        xml.SubElement(component, "File", Id="F" + key, Name=path.name,
                       Source="$(var.Stage)\\" + str(path))
        if path == Path("bin/aorta.exe"):
            editor = component

    # Remove only empty directories. Never recurse through user-created content.
    for node in directories.values():
        name = node.get("Id")
        xml.SubElement(editor, "RemoveFolder", Id="Remove" + name, Directory=name, On="uninstall")
    xml.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
    return "{" + guid(f"product/{version}/{identity.hexdigest()}") + "}"


def build(stage: Path, out: Path, version: str, wix: Path) -> str:
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version):
        raise ValueError("Expected a three-part numeric MSI version")
    major, minor, patch = map(int, version.split("."))
    if major > 255 or minor > 255 or patch > 65535:
        raise ValueError("MSI versions cannot exceed 255.255.65535")
    stage, out, wix = stage.resolve(), out.resolve(), wix.resolve()
    if out.is_relative_to(stage):
        raise ValueError("Write the MSI outside the staged payload")
    for name in ("bin/aorta.exe", "bin/assets/aorta.ico"):
        if not (stage / name).is_file():
            raise ValueError(f"Missing staged file: {name}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work = Path(temp)
        product = payload(stage, work / "Payload.wxs", version)
        subprocess.run([wix / "candle.exe", "-nologo", "-wx", "-arch", "x64",
                        f"-dProductCode={product}", f"-dUpgradeCode={UPGRADE_CODE}",
                        f"-dVersion={version}", f"-dStage={stage}", SOURCE, "Payload.wxs"],
                       cwd=work, check=True)
        # ICE91 concerns per-machine installs. Aorta only permits per-user installs.
        subprocess.run([wix / "light.exe", "-nologo", "-sice:ICE91", "-spdb", "-out",
                        "Aorta.msi", "Aorta.wixobj", "Payload.wixobj"], cwd=work, check=True)
        (work / "Aorta.msi").replace(out)
    return product


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--wix", type=Path, required=True, help="WiX 3.14 binary directory")
    args = parser.parse_args()
    print(build(args.stage, args.out, args.version, args.wix))
