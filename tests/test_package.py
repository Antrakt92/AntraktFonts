"""Exact client artifacts and containment/failure-path package regressions."""

import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import ANY, patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("provider_package", ROOT / "scripts/package.py")
PACKAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGE)


class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(PACKAGE, "read_inventory", wraps=PACKAGE.read_inventory) as capture:
            cls.packages = PACKAGE.archive_set(tuple(PACKAGE.FLAVORS), "0.0.0", fixture=True)
            capture.assert_called_once_with(ROOT, read_source=ANY)
        for flavor, (first, receipt) in cls.packages.items():
            second, second_receipt = PACKAGE.archive_bytes(flavor, "0.0.0", fixture=True)
            if first != second or receipt != second_receipt:
                raise AssertionError("Paired and single-client builds must produce identical ZIPs and receipts")

    def test_pair_contains_identical_common_files(self):
        retail, forever = (self.packages[flavor][0] for flavor in ("retail", "forever"))
        with zipfile.ZipFile(io.BytesIO(retail)) as first, zipfile.ZipFile(io.BytesIO(forever)) as second:
            self.assertEqual(first.namelist(), second.namelist())
            self.assertEqual(
                [name for name in first.namelist() if first.read(name) != second.read(name)],
                ["AntraktFonts/AntraktFonts.toc"],
            )

    def test_deterministic_exact_client_inventory_and_metadata(self):
        for flavor, (data, receipt) in self.packages.items():
            with self.subTest(flavor=flavor), zipfile.ZipFile(io.BytesIO(data)) as archive:
                expected = {"AntraktFonts/" + name for name in PACKAGE.read_inventory()}
                expected.add("AntraktFonts/AntraktFonts.toc")
                self.assertEqual(set(archive.namelist()), expected)
                self.assertEqual(len(archive.namelist()), len(expected))
                self.assertEqual(len(expected), 108)
                self.assertEqual(archive.testzip(), None)
                self.assertEqual(archive.read("AntraktFonts/fonts/AntraktUISans.ttf"),
                                 (ROOT / "baseline/AntraktUISans.ttf").read_bytes())
                self.assertEqual(archive.read("AntraktFonts/LICENSES/AntraktUISans/NOTICE.txt"),
                                 (ROOT / "baseline/NOTICE.txt").read_bytes())
                toc = archive.read("AntraktFonts/AntraktFonts.toc").decode()
                self.assertIn("## Version: 0.0.0\n", toc)
                self.assertIn("## Interface: " + PACKAGE.FLAVORS[flavor][1] + "\n", toc)
                self.assertIn("## X-AntraktFonts-Flavor: " + flavor + "\n", toc)
                self.assertNotIn("@project-version@", toc)
                self.assertIn("## IconTexture: Interface\\AddOns\\AntraktFonts\\media\\antrakt-fonts-addon.png\n", toc)
                icon = archive.read("AntraktFonts/media/antrakt-fonts-addon.png")
                self.assertEqual(icon, (ROOT / "media/antrakt-fonts-addon.png").read_bytes())
                self.assertEqual(icon[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(icon[25], 6)  # RGBA; transparent corners survive packaging.

                for info in archive.infolist():
                    self.assertEqual(info.date_time, (2000, 1, 1, 0, 0, 0))
                    self.assertNotIn("baseline", info.filename)
                    self.assertNotIn("consumer", info.filename)
                    self.assertNotIn("scripts/", info.filename)
                self.assertEqual(receipt["sha256"], PACKAGE.sha(data))
                self.assertTrue(receipt["fixtureOnly"])
                print("Fixture-only archive " + json.dumps(receipt, sort_keys=True))

    def test_archive_binaries_and_licenses_match_source(self):
        manifest = json.loads((ROOT / "catalog/fonts.json").read_text(encoding="utf-8"))
        for data, _ in self.packages.values():
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for font in manifest["fonts"]:
                    self.assertEqual(PACKAGE.sha(archive.read("AntraktFonts/" + font["path"])).upper(), font["sha256"])
                    self.assertEqual(PACKAGE.normalized_text_hash(archive.read("AntraktFonts/" + font["licenseFile"])).upper(), font["licenseSha256"])

    def test_unsafe_source_paths_and_reparse_input_are_rejected(self):
        for path in ("../LICENSE", "/LICENSE", "C:/LICENSE", "fonts\\face.ttf", "fonts/../../LICENSE"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                PACKAGE.safe_file(ROOT, path)
        real_lstat = os.lstat
        def reparse(path, *args, **kwargs):
            result = real_lstat(path, *args, **kwargs)
            if Path(path) == ROOT / "LICENSE":
                return SimpleNamespace(st_mode=result.st_mode, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            return result
        with patch.object(PACKAGE.os, "lstat", side_effect=reparse), self.assertRaises(ValueError):
            PACKAGE.safe_file(ROOT, "LICENSE")

    def test_real_symbolic_link_is_rejected_when_platform_allows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "actual").write_text("source")
            try:
                (root / "linked").symlink_to(root / "actual")
            except OSError as error:
                self.skipTest("OS does not permit symlink fixture: " + str(error))
            with self.assertRaises(ValueError):
                PACKAGE.safe_file(root, "linked")

    def test_invalid_versions_and_unprepared_release_fail_closed(self):
        for version in ("v1.2.3", "1.2.3-beta", "01.2.3", "1.2.3\n", "1.2", "1.2.999999999999", "0.0.0"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                PACKAGE.validate_version(version)
        with self.assertRaises(ValueError):
            PACKAGE.validate_version("1.2.3", fixture=True)
        with self.assertRaises(ValueError):
            PACKAGE.archive_bytes("retail", "1.2.3")

    def test_package_rejects_duplicate_library_manifest_keys(self):
        manifest_path = ROOT / "catalog/libraries.json"
        original_read = Path.read_bytes

        def duplicate_manifest(path):
            data = original_read(path)
            if path == manifest_path:
                return data.replace(b'"schemaVersion": 1', b'"schemaVersion": 2, "schemaVersion": 1', 1)
            return data

        with patch.object(Path, "read_bytes", duplicate_manifest):
            with self.assertRaisesRegex(ValueError, "Duplicate JSON key in catalog/libraries.json"):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_only_the_first_visible_release_can_authorize_a_package(self):
        snapshots = PACKAGE.read_inventory()
        with patch.object(PACKAGE, "read_inventory", return_value=snapshots):
            for prefix in ("", "  ", "<!--\n## 1.2.3 - Example\n-->\n", "~~~md\n## 1.2.3 - Example\n~~~\n"):
                snapshots["CHANGELOG.md"] = (
                    "# Changelog\n\n" + prefix + "## 1.2.4 - Current\n\n## 1.2.3 - Historical\n"
                ).encode()
                with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, "first release heading"):
                    with PACKAGE.archive_inputs(("retail", "forever"), "1.2.3"):
                        self.fail("A hidden or historical heading authorized a package")
            snapshots["CHANGELOG.md"] = b"# Changelog\r\n\r\n## 1.2.3 - Current\r\n\r\n## 1.2.2 - Older\r\n"
            with PACKAGE.archive_inputs(("retail", "forever"), "1.2.3") as (archives, _):
                for members in archives.values():
                    self.assertEqual(members["AntraktFonts/CHANGELOG.md"], snapshots["CHANGELOG.md"])

    def test_duplicate_or_stateful_dependent_toc_headers_are_rejected(self):
        original = PACKAGE.safe_file
        source = (ROOT / "AntraktFonts.toc").read_bytes()
        # The existing valid header remains present in each mutation. A substring
        # check must not bless conflicting/duplicate client metadata.
        for header in (
            "## Interface: 999999",
            "## Version: 1.2.3",
            "## X-AntraktFonts-Flavor: forever",
            "## interface: 120107",
            "## SavedVariables: SharedFontDB",
            "## SavedVariablesPerCharacter: SharedFontCharacterDB",
            "## Dependencies: StatsPro",
            "## RequiredDeps: DoYouNeedIt",
            "## RequiredDependencies: StatsPro",
            "## LoadOnDemand: 1",
            "## LoadWith: OtherAddon",
            "## Interface-Retail: 999999",
        ):
            class MutatedToc:
                def read_bytes(self):
                    return source + header.encode() + b"\n"
            def read(root, relative):
                path = original(root, relative)
                return MutatedToc() if relative == "AntraktFonts.toc" else path
            with self.subTest(header=header), patch.object(PACKAGE, "safe_file", side_effect=read), self.assertRaises(ValueError):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_output_never_overwrites_or_accepts_path_injection(self):
        with tempfile.TemporaryDirectory() as directory:
            target = PACKAGE.write_archive(b"fixture", "retail", "1.2.3", Path(directory))
            with self.assertRaises(FileExistsError):
                PACKAGE.write_archive(b"replacement", "retail", "1.2.3", Path(directory))
            self.assertEqual(target.read_bytes(), b"fixture")
            for flavor, version in (("../escape", "1.2.3"), ("retail", "../escape")):
                with self.assertRaises(ValueError):
                    PACKAGE.write_archive(b"fixture", flavor, version, Path(directory))

    def test_pair_output_collision_preserves_existing_archive(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            existing = PACKAGE.write_archive(b"existing", "forever", "1.2.3", output)
            with self.assertRaises(FileExistsError):
                PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual(list(output.iterdir()), [existing])
            self.assertEqual(existing.read_bytes(), b"existing")
        with tempfile.TemporaryDirectory() as directory:
            written = PACKAGE.write_archives(archives, "1.2.3", Path(directory))
            self.assertEqual({flavor: path.read_bytes() for flavor, path in written.items()}, archives)

    def test_pair_writes_do_not_expose_unfinished_archives(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        original_open = Path.open
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)

            def observed_open(path, mode="r", *args, **kwargs):
                if "x" in mode:
                    self.assertFalse(list(output.glob("*.zip")), "a final ZIP is visible before the write completed")
                    self.assertNotEqual(path.parent, output, "archive bytes must be staged before publication")
                return original_open(path, mode, *args, **kwargs)

            with patch.object(Path, "open", observed_open):
                written = PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual({flavor: path.read_bytes() for flavor, path in written.items()}, archives)

    def test_pair_resumes_from_an_identical_completed_archive(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            existing = PACKAGE.write_archive(archives["retail"], "retail", "1.2.3", output)
            original_stat = existing.stat()
            written = PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual({flavor: path.read_bytes() for flavor, path in written.items()}, archives)
            self.assertTrue(os.path.samestat(original_stat, existing.stat()))

    def test_pair_rechecks_a_reused_archive_after_publishing_its_peer(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        operation = "rename" if os.name == "nt" else "link"
        promote = getattr(os, operation)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            existing = PACKAGE.write_archive(archives["retail"], "retail", "1.2.3", output)

            def publish(source, target, *args, **kwargs):
                result = promote(source, target, *args, **kwargs)
                existing.write_bytes(b"edited fixture")
                return result

            with patch.object(os, operation, side_effect=publish):
                with self.assertRaisesRegex(ValueError, "Archive changed during publication"):
                    PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual(existing.read_bytes(), b"edited fixture")
            self.assertEqual((output / "AntraktFonts-1.2.3-forever.zip").read_bytes(), archives["forever"])

    def test_single_archive_detects_replacement_during_publication(self):
        operation = "rename" if os.name == "nt" else "link"
        promote = getattr(os, operation)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            final = output / "AntraktFonts-1.2.3-retail.zip"

            def publish(source, target, *args, **kwargs):
                result = promote(source, target, *args, **kwargs)
                replacement = output / "replacement"
                replacement.write_bytes(b"edited fixture")
                replacement.replace(final)
                return result

            with patch.object(os, operation, side_effect=publish):
                with self.assertRaisesRegex(ValueError, "Archive changed during publication"):
                    PACKAGE.write_archive(b"retail fixture", "retail", "1.2.3", output)
            self.assertEqual(final.read_bytes(), b"edited fixture")

    def test_pair_publish_collision_preserves_complete_outputs(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        operation = "rename" if os.name == "nt" else "link"
        promote = getattr(os, operation)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            competitor = output / "AntraktFonts-1.2.3-forever.zip"

            def publish(source, target, *args, **kwargs):
                if Path(target) == competitor:
                    competitor.write_bytes(b"competing archive")
                return promote(source, target, *args, **kwargs)

            with patch.object(os, operation, side_effect=publish):
                with self.assertRaises(FileExistsError):
                    PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual((output / "AntraktFonts-1.2.3-retail.zip").read_bytes(), archives["retail"])
            self.assertEqual(competitor.read_bytes(), b"competing archive")

    def test_pair_publish_collision_preserves_a_replaced_first_output(self):
        archives = {"retail": b"retail fixture", "forever": b"forever fixture"}
        operation = "rename" if os.name == "nt" else "link"
        promote = getattr(os, operation)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            retail = output / "AntraktFonts-1.2.3-retail.zip"
            forever = output / "AntraktFonts-1.2.3-forever.zip"

            def publish(source, target, *args, **kwargs):
                if Path(target) == forever:
                    replacement = output / "replacement"
                    replacement.write_bytes(b"replaced archive")
                    replacement.replace(retail)
                    forever.write_bytes(b"competing archive")
                return promote(source, target, *args, **kwargs)

            with patch.object(os, operation, side_effect=publish):
                with self.assertRaises(FileExistsError):
                    PACKAGE.write_archives(archives, "1.2.3", output)
            self.assertEqual(retail.read_bytes(), b"replaced archive")
            self.assertEqual(forever.read_bytes(), b"competing archive")

    def test_changed_font_binary_hash_is_rejected(self):
        original = Path.read_bytes
        font = ROOT / "fonts/DejaVuSans.ttf"

        def read(path):
            data = original(path)
            return data + b"changed" if path == font else data

        with patch.object(Path, "read_bytes", read):
            with self.assertRaisesRegex(ValueError, "Font binary differs from provenance"):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_baseline_notice_change_is_rejected_without_rebuilding_the_font(self):
        notice_path = ROOT / "baseline/NOTICE.txt"
        read_bytes = Path.read_bytes

        def read(path):
            return b"" if path == notice_path else read_bytes(path)

        with patch.object(Path, "read_bytes", read):
            with self.assertRaisesRegex(ValueError, "Changed baseline attribution notice"):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_baseline_license_change_is_rejected_without_rebuilding_the_font(self):
        original = Path.read_bytes
        license_file = ROOT / "baseline/licenses/NotoSans-OFL.txt"

        def read(path):
            data = original(path)
            return data + b"\nChanged license content\n" if path == license_file else data

        with patch.object(Path, "read_bytes", read):
            with self.assertRaisesRegex(ValueError, "Changed baseline license: licenses/NotoSans-OFL.txt"):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_font_changed_after_digest_check_cannot_enter_archive(self):
        original = PACKAGE.safe_file
        font_path = "fonts/DejaVuSans.ttf"
        reads = 0

        class ChangingFont:
            def read_bytes(self):
                nonlocal reads
                reads += 1
                data = (ROOT / font_path).read_bytes()
                return data if reads == 1 else data + b"modified"

        def source(root, relative):
            return ChangingFont() if relative == font_path else original(root, relative)

        with patch.object(PACKAGE, "safe_file", side_effect=source), self.assertRaises(ValueError):
            PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_inventory_uses_the_same_font_bytes_it_validated(self):
        source = "fonts/DejaVuSans.ttf"
        original = (ROOT / source).read_bytes()
        reads = 0

        def read(path):
            nonlocal reads
            if path == source:
                reads += 1
                return original if reads == 1 else b"Changed after validation"
            return (ROOT / path).read_bytes()

        self.assertEqual(PACKAGE.read_inventory(read_source=read)[source], original)
        self.assertEqual(reads, 1)

    def test_archive_requires_every_toc_load_target(self):
        snapshots = PACKAGE.read_inventory()
        del snapshots["libs/LibStub/LibStub.lua"]
        with patch.object(PACKAGE, "read_inventory", return_value=snapshots):
            with self.assertRaisesRegex(ValueError, "TOC references missing archive file"):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)

    def test_source_mutation_during_package_is_rejected(self):
        # Simulate an external edit while both archives are built from the snapshot.
        # Mutating an in-memory reader keeps the real checkout untouched.
        original_file = PACKAGE.safe_file
        original_close = zipfile.ZipFile.close
        compressed = False
        class DriftingSource:
            def read_bytes(self):
                data = (ROOT / "AntraktFonts.lua").read_bytes()
                return data + b"\n-- changed during packaging" if compressed else data
        def source(root, relative):
            path = original_file(root, relative)
            return DriftingSource() if relative == "AntraktFonts.lua" else path
        def close(archive):
            nonlocal compressed
            original_close(archive)
            compressed = True
        with patch.object(PACKAGE, "safe_file", side_effect=source), patch.object(zipfile.ZipFile, "close", close), self.assertRaisesRegex(ValueError, "Source changed during packaging"):
            PACKAGE.archive_set(("retail", "forever"), "0.0.0", fixture=True)

    def test_provenance_input_drift_during_pair_is_rejected(self):
        read_bytes = Path.read_bytes
        original_build = PACKAGE.build_archive
        compressed = False
        receipt = ROOT / "catalog/import-receipt.json"

        def read(path):
            data = read_bytes(path)
            return b"{}" if compressed and path == receipt else data

        def build(*args):
            nonlocal compressed
            result = original_build(*args)
            compressed = True
            return result

        with patch.object(Path, "read_bytes", read), patch.object(PACKAGE, "build_archive", build):
            with self.assertRaisesRegex(ValueError, "Source changed during packaging: catalog/import-receipt.json"):
                PACKAGE.archive_set(("retail", "forever"), "0.0.0", fixture=True)

    def test_generator_edit_during_packaging_is_rejected(self):
        read_bytes = Path.read_bytes
        original_build = PACKAGE.build_archive
        generator = ROOT / "tools/generate.py"
        compressed = False

        def read(path):
            data = read_bytes(path)
            return data + b"\n# Edited while packaging\n" if compressed and path == generator else data

        def build(*args):
            nonlocal compressed
            result = original_build(*args)
            compressed = True
            return result

        with patch.object(Path, "read_bytes", read), patch.object(PACKAGE, "build_archive", build):
            with self.assertRaisesRegex(ValueError, "Source changed during packaging: tools/generate.py"):
                PACKAGE.archive_set(("retail", "forever"), "0.0.0", fixture=True)

    def test_running_generator_leaves_no_bytecode_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(sys, "pycache_prefix", directory), patch.object(sys, "dont_write_bytecode", False):
                PACKAGE.archive_bytes("retail", "0.0.0", fixture=True)
            self.assertEqual(list(Path(directory).rglob("generate.*.pyc")), [])

    def test_relative_source_root_builds_the_same_archive(self):
        result = PACKAGE.archive_bytes("retail", "0.0.0", fixture=True, root=Path(os.path.relpath(ROOT)))
        self.assertEqual(result, self.packages["retail"])


if __name__ == "__main__":
    unittest.main()
