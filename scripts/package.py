"""Build exact, deterministic client archives without publishing or installing."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import cache
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from tempfile import TemporaryDirectory
from types import ModuleType
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FLAVORS = {
    "retail": ("AntraktFonts.toc", "120107"),
    "forever": ("AntraktFonts_Forever.toc", "16001"),
}
MEMBER_ROOT = "AntraktFonts/"
MEMBER_SYSTEM = 3
MEMBER_ATTRIBUTES = 0o100644 << 16
BASELINE_NOTICE_SHA256 = "18ecbba4f47b263bca89d5dc340010db786ba5c1f7eeb1eeaa7f8d0e81234c03"
BASELINE_LICENSES = (
    "licenses/Apache-2.0.txt", "licenses/Droid-NOTICE.txt",
    "licenses/Droid-README.txt", "licenses/NotoSans-OFL.txt",
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_file(root: Path, relative: str) -> Path:
    parts = PurePosixPath(relative).parts
    if "\\" in relative or ":" in relative or not parts or PurePosixPath(relative).is_absolute() or any(part in (".", "..") for part in parts):
        raise ValueError(f"Unsafe package path: {relative}")
    root = root.resolve(strict=True)
    current = root
    for part in parts:
        current /= part
        info = os.lstat(current)
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise ValueError(f"Reparse points are forbidden in package inputs: {relative}")
    if not current.resolve(strict=True).is_relative_to(root) or not current.is_file():
        raise ValueError(f"Package input escapes source root: {relative}")
    return current


def normalized_text_hash(data: bytes) -> str:
    return sha(data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode())


def validate_version(version: str, fixture: bool = False) -> None:
    component = r"(?:0|[1-9][0-9]{0,8})"
    if not re.fullmatch(rf"{component}\.{component}\.{component}", version):
        raise ValueError("Version must be a canonical bounded MAJOR.MINOR.PATCH")
    if fixture and version != "0.0.0":
        raise ValueError("The disposable fixture bypass is restricted to 0.0.0")
    if not fixture and version == "0.0.0":
        raise ValueError("0.0.0 is reserved for disposable package fixtures")


def validate_toc(text: str, flavor: str, interface: str) -> list[str]:
    headers: dict[str, list[str]] = {}
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("##"):
            if ":" not in line:
                raise ValueError("Malformed TOC metadata header")
            key, value = line[2:].split(":", 1)
            headers.setdefault(key.strip().lower(), []).append(value.strip())
        elif line and not line.startswith("#"):
            entries.append(line.replace("\\", "/"))
    for key, expected in {
        "interface": interface,
        "version": "@project-version@",
        "x-antraktfonts-flavor": flavor,
        "x-curse-project-id": "1783613",
        "icontexture": "Interface\\AddOns\\AntraktFonts\\media\\antrakt-fonts-addon.png",
    }.items():
        if headers.get(key) != [expected]:
            raise ValueError(f"TOC requires one matching {key} header")
    for key in (
        "savedvariables", "savedvariablespercharacter", "dependencies",
        "requireddeps", "requireddependencies", "loadondemand", "loadwith",
    ):
        if key in headers:
            raise ValueError(f"Stateless independent provider forbids TOC header: {key}")
    if any(key.startswith("interface-") for key in headers):
        raise ValueError("Client archive must use only its selected Interface header")
    if text.count("@project-version@") != 1:
        raise ValueError("TOC version placeholder must occur exactly once")
    if entries != ["libs/LibStub/LibStub.lua", "libs/CallbackHandler-1.0/CallbackHandler-1.0.lua", "libs/LibSharedMedia-3.0/LibSharedMedia-3.0.lua", "AntraktFonts_Catalog.lua", "AntraktFonts_Query.lua", "AntraktFonts_Picker.lua", "AntraktFonts.lua"]:
        raise ValueError("Unexpected TOC load order or runtime file")
    return entries


def read_inventory(root: Path = ROOT, *, read_source: Callable[[str], bytes] | None = None) -> dict[str, bytes]:
    """Read and validate the exact bytes to archive, excluding the client TOC."""
    root = root.resolve(strict=True)

    @cache
    def read(path: str) -> bytes:
        return read_source(path) if read_source is not None else safe_file(root, path).read_bytes()

    generator_path = "tools/generate.py"
    generator = ModuleType("antrakt_generate")
    generator.__file__ = str(root / generator_path)
    # Execute the checked source bytes without consulting or creating an import cache.
    exec(compile(read(generator_path), generator.__file__, "exec"), vars(generator))
    for path, expected in generator.outputs(read).items():
        relative = path.relative_to(root).as_posix()
        if read(relative) != expected:
            raise ValueError(f"Generated source differs: {relative}")

    def metadata(path: str) -> dict:
        return generator.decode_metadata(read(path), path)

    font_manifest = metadata("catalog/fonts.json")
    lib_manifest = metadata("catalog/libraries.json")
    baseline_materials = metadata("baseline/sources.json")
    if lib_manifest["schemaVersion"] != 1 or baseline_materials["schemaVersion"] != 1:
        raise ValueError("Unsupported package source manifest")
    snapshots = {}

    def snapshot(path: str) -> bytes:
        if path not in snapshots:
            snapshots[path] = read(path)
        return snapshots[path]

    for path in ("AntraktFonts.lua", "AntraktFonts_Catalog.lua", "AntraktFonts_Query.lua", "AntraktFonts_Picker.lua", "LICENSE", "THIRD-PARTY-NOTICES.md", "CHANGELOG.md", "media/antrakt-fonts-addon.png"):
        snapshot(path)
    snapshots["fonts/AntraktUISans.ttf"] = read("baseline/AntraktUISans.ttf")
    baseline_notice = read("baseline/NOTICE.txt")
    if sha(baseline_notice) != BASELINE_NOTICE_SHA256:
        raise ValueError("Changed baseline attribution notice")
    snapshots["LICENSES/AntraktUISans/NOTICE.txt"] = baseline_notice
    licenses = [entry for entry in baseline_materials["materials"] if entry["path"] in BASELINE_LICENSES]
    license_hashes = {entry["path"]: entry["sha256"] for entry in licenses}
    if license_hashes.keys() != set(BASELINE_LICENSES) or len(licenses) != len(BASELINE_LICENSES):
        raise ValueError("Expected one provenance record for each packaged baseline license")
    for path in BASELINE_LICENSES:
        data = read("baseline/" + path)
        if sha(data) != license_hashes[path]:
            raise ValueError(f"Changed baseline license: {path}")
        snapshots["LICENSES/AntraktUISans/" + path] = data
    notice = snapshots["THIRD-PARTY-NOTICES.md"].decode("utf-8")
    for font in font_manifest["fonts"] + metadata("catalog/additions.json")["fonts"]:
        for path in (font["path"], font["licenseFile"]):
            if path not in notice:
                raise ValueError(f"Missing font notice: {path}")
            snapshot(path)
    for lib in lib_manifest["libraries"]:
        if normalized_text_hash(snapshot(lib["Path"])).upper() != lib["RuntimeSha256"]:
            raise ValueError(f"Changed bundled library: {lib['Path']}")
        if lib["Path"] not in notice:
            raise ValueError(f"Missing library notice: {lib['Path']}")
        if lib["LicenseFile"]:
            if normalized_text_hash(snapshot(lib["LicenseFile"])).upper() != lib["LicenseTextSha256"]:
                raise ValueError(f"Changed library license: {lib['LicenseFile']}")
        for key, value in lib.items():
            if value and key != "Path" and value not in notice:
                raise ValueError(f"Incomplete library notice {lib['Project']}: {key}")
    # Unexpected asset files are rejected rather than silently shipped or ignored.
    for directory in ("fonts", "libs", "LICENSES"):
        base = root / directory
        for current, directories, files in os.walk(base, followlinks=False):
            for name in directories + files:
                path = Path(current) / name
                info = os.lstat(path)
                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                    raise ValueError(f"Reparse point in asset tree: {path.relative_to(root)}")
            for name in files:
                relative = (Path(current) / name).relative_to(root).as_posix()
                if relative not in snapshots:
                    raise ValueError(f"Unexpected asset: {relative}")
    return snapshots


@contextmanager
def archive_inputs(
    flavors: tuple[str, ...], version: str, *, fixture: bool = False, root: Path = ROOT
) -> Iterator[tuple[dict[str, dict[str, bytes]], dict[str, bytes]]]:
    """Provide validated installable files and unexpanded TOCs from one source snapshot."""
    validate_version(version, fixture)
    if not flavors or len(set(flavors)) != len(flavors) or any(flavor not in FLAVORS for flavor in flavors):
        raise ValueError("Select distinct known client flavors")
    root = root.resolve(strict=True)
    source_snapshot = {}

    def read_source(path: str) -> bytes:
        if path not in source_snapshot:
            source_snapshot[path] = safe_file(root, path).read_bytes()
        return source_snapshot[path]

    snapshots = read_inventory(root, read_source=read_source)
    if not fixture:
        # Only the release directly below the title can authorize a build. Never scan
        # past a preamble into a commented example, fenced block or older release.
        lines = (line for line in snapshots["CHANGELOG.md"].decode("utf-8-sig").splitlines() if line.strip())
        title, heading = next(lines, ""), next(lines, "")
        if title != "# Changelog" or not re.fullmatch(r"##[ \t]+" + re.escape(version) + r"(?: - .+)?", heading):
            raise ValueError("Requested version must match the first release heading in CHANGELOG.md")
    tocs, members = {}, {}
    common = {MEMBER_ROOT + path: data for path, data in snapshots.items()}
    for flavor in flavors:
        toc_path, interface = FLAVORS[flavor]
        toc = read_source(toc_path)
        text = toc.decode("utf-8")
        for entry in validate_toc(text, flavor, interface):
            if entry not in snapshots:
                raise ValueError(f"TOC references missing archive file: {entry}")
        tocs[flavor] = toc
        members[flavor] = {**common, MEMBER_ROOT + "AntraktFonts.toc": text.replace("@project-version@", version).encode()}
    yield members, tocs
    for source, expected in source_snapshot.items():
        if safe_file(root, source).read_bytes() != expected:
            raise ValueError(f"Source changed during packaging: {source}")


def archive_set(
    flavors: tuple[str, ...], version: str, *, fixture: bool = False, root: Path = ROOT
) -> dict[str, tuple[bytes, dict]]:
    with archive_inputs(flavors, version, fixture=fixture, root=root) as (members, tocs):
        common_hashes = {
            name.removeprefix(MEMBER_ROOT): sha(data)
            for name, data in members[flavors[0]].items() if name != MEMBER_ROOT + "AntraktFonts.toc"
        }
        archives = {}
        for flavor in flavors:
            hashes = {**common_hashes, "AntraktFonts.toc": sha(tocs[flavor])}
            receipt = sha(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode())
            archives[flavor] = build_archive(flavor, version, fixture, members[flavor], receipt)
    return archives


def build_archive(
    flavor: str, version: str, fixture: bool, entries: dict[str, bytes], source_receipt: str
) -> tuple[bytes, dict]:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(entries.items()):
            entry = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            entry.create_system = MEMBER_SYSTEM
            entry.external_attr = MEMBER_ATTRIBUTES
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data, compresslevel=9)
    data = output.getvalue()
    return data, {"flavor": flavor, "version": version, "fixtureOnly": fixture, "sha256": sha(data), "bytes": len(data), "fileCount": len(entries), "sourceInventorySha256": source_receipt}


def archive_bytes(flavor: str, version: str, *, fixture: bool = False, root: Path = ROOT) -> tuple[bytes, dict]:
    return archive_set((flavor,), version, fixture=fixture, root=root)[flavor]


def archive_matches(target: Path, data: bytes, info: os.stat_result) -> bool:
    return (
        stat.S_ISREG(info.st_mode)
        and not getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        and info.st_size == len(data)
        and target.read_bytes() == data
    )


def write_archives(archives: dict[str, bytes], version: str, output: Path) -> dict[str, Path]:
    validate_version(version)
    if not archives or any(flavor not in FLAVORS for flavor in archives):
        raise ValueError("Unknown client flavor")
    output = output.absolute()
    for path in (output, *output.parents):
        if path.exists():
            info = os.lstat(path)
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                raise ValueError("Output directory contains a reparse point")
    output.mkdir(parents=True, exist_ok=True)
    targets = {flavor: output / f"AntraktFonts-{version}-{flavor}.zip" for flavor in archives}
    pending = {}
    for flavor, target in targets.items():
        if not target.resolve().is_relative_to(output.resolve()):
            raise ValueError("Archive target escapes output directory")
        try:
            existing = target.lstat()
        except FileNotFoundError:
            pending[flavor] = target
            continue
        if len(archives) == 1 or not archive_matches(target, archives[flavor], existing):
            raise FileExistsError(f"Archive already exists: {target}")
    if pending:
        with TemporaryDirectory(prefix=".antraktfonts-", dir=output) as directory:
            staged = {}
            for flavor, target in pending.items():
                path = Path(directory) / (target.name + ".part")
                with path.open("xb") as stream:
                    stream.write(archives[flavor])
                staged[flavor] = path
            # Leave complete outputs in place on error. A retry can reuse their exact bytes.
            for flavor, target in pending.items():
                # Windows rename is exclusive. POSIX rename would replace a competing file.
                if os.name == "nt":
                    staged[flavor].rename(target)
                else:
                    os.link(staged[flavor], target)
    for flavor, target in targets.items():
        if not archive_matches(target, archives[flavor], target.lstat()):
            raise ValueError(f"Archive changed during publication: {target}")
    return targets


def write_archive(data: bytes, flavor: str, version: str, output: Path) -> Path:
    return write_archives({flavor: data}, version, output)[flavor]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flavor", choices=(*FLAVORS, "both"), required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / ".release")
    args = parser.parse_args()
    flavors = tuple(FLAVORS) if args.flavor == "both" else (args.flavor,)
    archives = archive_set(flavors, args.version)
    paths = write_archives({flavor: data for flavor, (data, _) in archives.items()}, args.version, args.output)
    receipts = [{"archive": str(paths[flavor]), **receipt} for flavor, (_, receipt) in archives.items()]
    print(json.dumps({"archives": receipts} if args.flavor == "both" else receipts[0], indent=2))


if __name__ == "__main__":
    main()
