"""Check imported assets, generated contracts and real Lua consumers offline."""

import copy
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generate", ROOT / "tools/generate.py")
GENERATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GENERATOR)


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = GENERATOR.build_contract()
        cls.source = json.loads((ROOT / "catalog/fonts.json").read_text())
        cls.additions = GENERATOR.read_json("catalog/additions.json")["fonts"]
        cls.records = {record["id"]: record for record in cls.contract["fonts"]}
        cls.corpus = json.loads((ROOT / "baseline/corpus.json").read_text())

    def test_provider_client_tocs_have_real_curseforge_identity(self):
        for name in ("AntraktFonts.toc", "AntraktFonts_Forever.toc"):
            with self.subTest(toc=name):
                headers = [line.strip() for line in (ROOT / name).read_text(encoding="utf-8").splitlines()
                           if line.lower().startswith("## x-curse-project-id:")]
                self.assertEqual(headers, ["## X-Curse-Project-ID: 1783613"])

    def test_client_tocs_match_except_for_client_specific_headers(self):
        for retail, forever, different_headers in (
            ("AntraktFonts.toc", "AntraktFonts_Forever.toc",
             ("## Interface:", "## Title:", "## X-AntraktFonts-Flavor:")),
            ("examples/IndependentFonts.toc", "examples/IndependentFonts_Forever.toc",
             ("## Interface:",)),
        ):
            with self.subTest(retail=retail, forever=forever):
                retail_lines = (ROOT / retail).read_text(encoding="utf-8").splitlines()
                forever_lines = (ROOT / forever).read_text(encoding="utf-8").splitlines()
                for header in different_headers:
                    retail_values = [line for line in retail_lines if line.startswith(header)]
                    forever_values = [line for line in forever_lines if line.startswith(header)]
                    self.assertEqual(len(retail_values), 1, header)
                    self.assertEqual(len(forever_values), 1, header)
                    self.assertNotEqual(retail_values, forever_values)
                self.assertEqual(
                    [line for line in retail_lines if not line.startswith(different_headers)],
                    [line for line in forever_lines if not line.startswith(different_headers)],
                )

    def test_packager_rejects_wrong_missing_and_duplicate_curseforge_identity(self):
        spec = importlib.util.spec_from_file_location("package_identity", ROOT / "scripts/package.py")
        package = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(package)
        header = "## X-Curse-Project-ID: 1783613"
        for flavor, (name, interface) in package.FLAVORS.items():
            source = (ROOT / name).read_text(encoding="utf-8")
            valid = source if header in source else header + "\n" + source
            package.validate_toc(valid, flavor, interface)
            for mutation, text in (
                ("missing", valid.replace(header + "\n", "")),
                ("wrong", valid.replace(header, "## X-Curse-Project-ID: 1783614")),
                ("not-numeric", valid.replace(header, "## X-Curse-Project-ID: unknown")),
                ("leading-zero", valid.replace(header, "## X-Curse-Project-ID: 01783613")),
                ("duplicate", valid + header + "\n"),
                ("duplicate-case", valid + "## x-curse-project-id: 1783613\n"),
            ):
                with self.subTest(flavor=flavor, mutation=mutation), self.assertRaisesRegex(ValueError, "x-curse-project-id"):
                    package.validate_toc(text, flavor, interface)

    def test_generated_files_and_export_digests_are_exact(self):
        for path, data in GENERATOR.outputs().items():
            self.assertEqual(path.read_bytes(), data, path.name)
        exported = json.loads((ROOT / "consumer/files.json").read_text())
        for name, digest in exported["modules"].items():
            self.assertEqual(GENERATOR.sha((ROOT / "consumer" / name).read_bytes()), digest)
        self.assertEqual(exported["catalogRevision"], self.contract["catalogRevision"])

    def test_provider_revision_depends_only_on_public_catalogue(self):
        original = GENERATOR.provider_catalog(self.contract)
        expected_payload = {
            "formatMajor": self.contract["formatMajor"],
            "fonts": self.contract["fonts"],
            "baseline": {
                **self.contract["baseline"],
                "path": r"Interface\AddOns\AntraktFonts\fonts\AntraktUISans.ttf",
            },
        }
        self.assertEqual(original, {
            "catalogRevision": GENERATOR.sha(GENERATOR.canonical(expected_payload)),
            **expected_payload,
        })

        private_change = copy.deepcopy(self.contract)
        private_change.pop("catalogRevision")
        private_change["messages"]["enUS"]["title"] += "!"
        private_change["catalogRevision"] = GENERATOR.sha(GENERATOR.canonical(private_change))
        self.assertNotEqual(private_change["catalogRevision"], self.contract["catalogRevision"])
        self.assertEqual(GENERATOR.provider_catalog(private_change), original)

        private_change["baseline"]["name"] += " Updated"
        self.assertNotEqual(GENERATOR.provider_catalog(private_change)["catalogRevision"],
                            original["catalogRevision"])

    def test_metadata_rejects_duplicate_keys_before_receipt_validation(self):
        source = GENERATOR.read_bytes("catalog/fonts.json")
        ambiguous = source.replace(b'"schemaVersion": 1,', b'"schemaVersion": 0, "schemaVersion": 1,', 1)
        coverage = GENERATOR.read_bytes("catalog/ui-coverage.json")
        ambiguous_coverage = coverage.replace(b'"U+2026":', b'"U+2026": [], "U+2026":', 1)
        read_bytes = GENERATOR.read_bytes
        for path, original, changed, key in (
            ("catalog/fonts.json", source, ambiguous, "schemaVersion"),
            ("catalog/ui-coverage.json", coverage, ambiguous_coverage, "U+2026"),
        ):
            self.assertNotEqual(changed, original)
            self.assertEqual(json.loads(changed), json.loads(original))

            def read_fixture(filename):
                return changed if filename == path else read_bytes(filename)

            message = re.escape(f"Duplicate JSON key in {path}: {key!r}")
            with self.subTest(path=path, reader="snapshot"), self.assertRaisesRegex(ValueError, message):
                GENERATOR.build_contract(read_fixture)
            with (self.subTest(path=path, reader="default"),
                  patch.object(GENERATOR, "read_bytes", side_effect=read_fixture),
                  self.assertRaisesRegex(ValueError, message)):
                GENERATOR.build_contract()

    def test_collection_cannot_reuse_the_baseline_id(self):
        source = copy.deepcopy(self.source)
        source["fonts"][0]["id"] = self.contract["baseline"]["id"]
        read_json = GENERATOR.read_json

        def read_with_conflict(path):
            return source if path == "catalog/fonts.json" else read_json(path)

        with patch.object(GENERATOR, "read_json", side_effect=read_with_conflict):
            with self.assertRaisesRegex(ValueError, "Reserved baseline font ID"):
                GENERATOR.build_contract()

    def test_collection_cannot_reuse_the_baseline_filename(self):
        source = copy.deepcopy(self.source)
        original_path = ROOT / source["fonts"][0]["path"]
        source["fonts"][0]["path"] = "fonts/ANTRAKTUISANS.ttf"
        colliding_path = ROOT / source["fonts"][0]["path"]
        read_json, read_bytes = GENERATOR.read_json, Path.read_bytes
        receipt = read_json("catalog/import-receipt.json")
        reviewed = {**source, "fonts": [{k: v for k, v in row.items() if k != "id"} for row in source["fonts"]]}
        receipt["canonicalManifestSha256WithoutAddedIds"] = GENERATOR.sha(GENERATOR.canonical(reviewed))

        replacements = {"catalog/fonts.json": source, "catalog/import-receipt.json": receipt}

        def read_with_conflict(path):
            return replacements[path] if path in replacements else read_json(path)

        def read_relocated_font(path):
            return read_bytes(original_path if path == colliding_path else path)

        with (patch.object(GENERATOR, "read_json", side_effect=read_with_conflict),
              patch.object(Path, "read_bytes", read_relocated_font),
              self.assertRaisesRegex(ValueError, "Reserved baseline font filename")):
            GENERATOR.build_contract()

    def test_collection_cannot_reuse_the_baseline_name(self):
        source = GENERATOR.read_json("catalog/additions.json")
        source["fonts"][0]["name"] = self.contract["baseline"]["name"]

        def read(path):
            return GENERATOR.canonical(source) if path == "catalog/additions.json" else GENERATOR.read_bytes(path)

        with self.assertRaisesRegex(ValueError, "Reserved baseline font name"):
            GENERATOR.build_contract(read)

    def test_original_inventory_and_declared_hashes_are_preserved(self):
        fonts = self.source["fonts"]
        self.assertEqual(len(fonts), 46)
        # The original import receipt predates the IDs stored by addons.
        paths = {font["id"]: font["path"] for font in fonts}
        self.assertEqual(GENERATOR.sha(GENERATOR.canonical(paths)),
                         "977579d044ee40b3f4cc75b67d093555fc2cd20dd49565c654907188dbb4ceff")
        self.assertEqual(sum((ROOT / font["path"]).stat().st_size for font in fonts), 68465504)
        self.assertEqual(len(self.additions), 4)
        self.assertEqual(GENERATOR.sha(GENERATOR.canonical(GENERATOR.read_json("catalog/additions.json"))),
                         "c57aaf14e64713c4244dc440b04c53b15540d170aa21f2c81f4c7dba8c3bb942")
        fonts = fonts + self.additions
        expected = {font["path"] for font in fonts}
        expected.update(font["licenseFile"] for font in fonts)
        actual = {path.relative_to(ROOT).as_posix() for path in (ROOT / "fonts").rglob("*") if path.is_file()}
        self.assertEqual(expected, actual)
        for font in fonts:
            self.assertEqual(GENERATOR.sha((ROOT / font["path"]).read_bytes()).upper(), font["sha256"])
            self.assertEqual(GENERATOR.sha((ROOT / font["licenseFile"]).read_bytes()).upper(), font["licenseSha256"])

    def test_path_aliases_resolve_owned_identity_without_name_guessing(self):
        aliases = {}
        for font in self.source["fonts"] + self.additions:
            record = self.records[font["id"]]
            self.assertEqual(record["name"], font["name"])
            self.assertEqual(record["path"], "Interface\\AddOns\\AntraktFonts\\" + font["path"].replace("/", "\\"))
            self.assertEqual(record["sha256"].upper(), font["sha256"])
            for key in GENERATOR.GLYPH_FIELDS:
                if key != "japanese":
                    self.assertEqual(record[key], font.get(key, key == "latin"))
            for path in record["aliases"]:
                self.assertNotIn(path.lower(), aliases)
                aliases[path.lower()] = record["id"]
        self.assertEqual(aliases["interface\\addons\\statspro\\fonts\\firamono-regular.ttf"], "hack")
        self.assertEqual(aliases["interface\\addons\\doyouneedit\\fonts\\liberationmono-regular.ttf"], "hack")
        self.assertNotIn("hack-regular.ttf", aliases)
        self.assertEqual(len(aliases), 96)

    def test_retired_paths_are_unambiguous_and_map_to_canonical_targets(self):
        source = copy.deepcopy(self.source)
        receipt = GENERATOR.read_json("catalog/import-receipt.json")

        def build(retired):
            source["retiredFonts"] = retired
            reviewed = {**source, "fonts": [{key: value for key, value in font.items() if key != "id"}
                                             for font in source["fonts"]]}
            receipt["canonicalManifestSha256WithoutAddedIds"] = GENERATOR.sha(GENERATOR.canonical(reviewed))
            fixtures = {"catalog/fonts.json": GENERATOR.canonical(source),
                        "catalog/import-receipt.json": GENERATOR.canonical(receipt)}
            return GENERATOR.build_contract(lambda path: fixtures[path] if path in fixtures else GENERATOR.read_bytes(path))

        catalog = build({"FiraMono-Regular.ttf": "hAcK-Regular.ttf"})
        self.assertEqual(catalog["retiredFonts"], {"FiraMono-Regular.ttf": "Hack-Regular.ttf"})
        hack = next(font for font in catalog["fonts"] if font["id"] == "hack")
        for addon in ("StatsPro", "DoYouNeedIt"):
            self.assertIn(f"Interface\\AddOns\\{addon}\\fonts\\FiraMono-Regular.ttf", hack["aliases"])

        for retired in (
            {"dEjAvUsAnS.ttf": "Hack-Regular.ttf"},
            {"antraktuisans.ttf": "Hack-Regular.ttf"},
            {"old.ttf": "Hack-Regular.ttf", "Old.ttf": "DejaVuSans.ttf"},
            {"old.ttf": "missing.ttf"},
            {"old.ttf": []},
            {("a" * 126) + ".ttf": "Hack-Regular.ttf"},
        ):
            with self.subTest(retired=retired), self.assertRaisesRegex(ValueError, "retired font"):
                build(retired)

    def test_real_binary_glyph_flags_retain_original_language_contract(self):
        required = {field: set() for field in GENERATOR.GLYPH_FIELDS}
        required["latin"].update(range(32, 127))
        required["cyrillic"] = set(range(0x410, 0x450)) | {0x401, 0x451}
        required["japanese"] = set(range(0x3041, 0x3094)) | set(range(0x30A1, 0x30F7))
        for locale, codes in self.corpus["locales"]["StatsPro"].items():
            if locale in GENERATOR.WESTERN_LOCALES:
                required["latin"].update(code for code in codes if 0xC0 <= code <= 0x24F and code not in (0xD7, 0xF7))
            elif locale in ("zhCN", "zhTW"):
                required["hans" if locale == "zhCN" else "hant"].update(code for code in codes if 0x3400 <= code <= 0x9FFF)
            elif locale == "koKR":
                required["hangul"].update(code for code in codes if 0xAC00 <= code <= 0xD7A3)
        for font in self.source["fonts"] + self.additions:
            binary = TTFont(ROOT / font["path"])
            codes = set(binary.getBestCmap())
            self.assertNotIn("fvar", binary)
            for field, needed in required.items():
                self.assertEqual(needed <= codes, font.get(field, field == "latin"), (font["name"], field))
            if "latinLocales" in font:
                for locale in GENERATOR.WESTERN_LOCALES:
                    needed = set(range(32, 127)) | {code for code in self.corpus["locales"]["StatsPro"][locale] if 0xC0 <= code <= 0x24F and code not in (0xD7, 0xF7)}
                    self.assertEqual(needed <= codes, locale in font["latinLocales"], (font["name"], locale))

    def test_measurements_cover_actual_cmaps_and_glyph_widths(self):
        measurements = GENERATOR.read_json("catalog/measurements.json")
        faces = self.source["fonts"] + self.additions + [{"id": "antrakt-ui-sans", "path": "baseline/AntraktUISans.ttf"}]
        for face in faces:
            path = ROOT / face["path"]
            data = measurements[GENERATOR.sha(path.read_bytes())]
            with self.subTest(font=face["id"]), TTFont(path, lazy=True) as binary:
                points = {int(page) * 256 + offset
                          for page, digits in data["pages"].items()
                          for offset in range(256)
                          if int(digits[offset // 4], 16) & (1 << (offset % 4))}
                cmap = binary.getBestCmap()
                self.assertEqual(points, set(cmap))
                def width(code):
                    return binary["hmtx"][cmap[code]][0]
                traits = data["traits"]
                widths = [width(c) for c in range(48, 58)]
                self.assertEqual(traits["equalDigits"], max(widths) == min(widths))
                self.assertEqual(traits["digitWidth"], round(sum(widths) * 100 / binary["head"].unitsPerEm))
                self.assertEqual(traits["style"] == "mono",
                                 all(c in cmap and width(c) == widths[0] for c in range(32, 127)))

    def test_ui_coverage_matches_font_cmaps(self):
        kana = set(range(0x3041, 0x3094)) | set(range(0x30A1, 0x30F7))
        japanese = kana | set(map(ord, "内応戦択数検横読録闘々ー、。"))
        for font in self.source["fonts"] + self.additions:
            record = self.records[font["id"]]
            with TTFont(ROOT / font["path"], lazy=True) as binary:
                cmap = binary.getBestCmap()
            with self.subTest(font=font["id"], coverage="japanese"):
                self.assertEqual(record["japanese"], japanese <= cmap.keys())
            with self.subTest(font=font["id"], coverage="kana"):
                self.assertEqual(record.get("kana"), kana <= cmap.keys())
            with self.subTest(font=font["id"], coverage="punctuation"):
                self.assertEqual(record.get("punctuation"), {
                    f"U+{ord(char):04X}": ord(char) in cmap for char in "·…–—−→↑↓×•⚠✓№∞★"
                })
        with TTFont(ROOT / "baseline/AntraktUISans.ttf", lazy=True) as binary:
            baseline_codes = binary.getBestCmap().keys()
        self.assertEqual(self.contract["baseline"].get("kana"), kana <= baseline_codes)

    def test_all_new_copy_is_localized_and_covered_by_baseline(self):
        codes = set(TTFont(ROOT / "baseline/AntraktUISans.ttf").getBestCmap())
        self.assertEqual(set(self.contract["messages"]), GENERATOR.LOCALES)
        for locale, values in self.contract["messages"].items():
            self.assertEqual(set(values), GENERATOR.MESSAGE_KEYS)
            for key, text in values.items():
                self.assertEqual({ord(char) for char in text} - codes, set(), (locale, key))
        self.assertEqual(self.contract["baseline"]["file"], "AntraktUISans.ttf")
        self.assertNotIn("path", self.contract["baseline"])
        self.assertEqual(set(self.contract["links"]), {"github", "curseforge", "wago"})

    def test_explicit_enable_action_copy_is_localized_and_bounded(self):
        for locale, values in self.contract["messages"].items():
            with self.subTest(locale=locale):
                for key in ("enable", "reloadRequired", "enableFailed", "reload"):
                    self.assertIn(key, values)
                    self.assertNotIn("%", values[key])
                self.assertEqual(len({values[key] for key in ("enable", "reloadRequired", "enableFailed", "reload", "notLoaded", "disabled")}), 6)
        original = GENERATOR.read_json
        for key in ("enable", "reloadRequired", "enableFailed", "reload"):
            for mutation in ("missing", "placeholder"):
                altered = copy.deepcopy(original("catalog/messages.json"))
                if mutation == "missing":
                    altered["locales"]["enUS"].pop(key)
                else:
                    altered["locales"]["enUS"][key] = "Unexpected %s placeholder"
                with self.subTest(key=key, mutation=mutation), patch.object(GENERATOR, "read_json", side_effect=lambda path: altered if path == "catalog/messages.json" else original(path)):
                    with self.assertRaises(ValueError):
                        GENERATOR.build_contract()

    def test_message_templates_reject_a_trailing_percent(self):
        path = "catalog/messages.json"
        for field in ("selectedMissing", "downloadReduction"):
            source = GENERATOR.read_json(path)
            source["locales"]["enUS"][field] += " 99%"
            changed = GENERATOR.canonical(source)

            def read_fixture(filename):
                return changed if filename == path else GENERATOR.read_bytes(filename)

            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Unexpected message placeholders"):
                GENERATOR.build_contract(read_fixture)

    def test_not_loaded_guidance_is_localized_and_bounded(self):
        for locale, values in self.contract["messages"].items():
            with self.subTest(locale=locale):
                self.assertEqual(len(values), 20)
                self.assertIn("notLoaded", values)
                self.assertNotEqual(values["notLoaded"], values["disabled"])
                self.assertNotEqual(values["notLoaded"], values["settingsMissing"])
                self.assertNotIn("%", values["notLoaded"])
        original = GENERATOR.read_json
        for mutation in ("missing", "extra", "placeholder"):
            altered = copy.deepcopy(original("catalog/messages.json"))
            if mutation == "missing":
                altered["locales"]["enUS"].pop("notLoaded")
            elif mutation == "extra":
                altered["locales"]["enUS"]["unboundedState"] = "Unexpected state"
            else:
                altered["locales"]["enUS"]["notLoaded"] = "Unexpected %s placeholder"
            with self.subTest(mutation=mutation), patch.object(
                GENERATOR, "read_json", side_effect=lambda path: altered if path == "catalog/messages.json" else original(path)
            ):
                with self.assertRaises(ValueError):
                    GENERATOR.build_contract()

    def test_invalid_distribution_links_and_duplicate_id_are_rejected(self):
        original = GENERATOR.read_json
        for bad_source in ("catalog/distribution.json", "catalog/fonts.json"):
            altered = copy.deepcopy(original(bad_source))
            if bad_source.endswith("distribution.json"):
                altered["github"] = "https://unrelated.invalid/owner/repo"
            else:
                altered["fonts"][1]["id"] = altered["fonts"][0]["id"]
            with self.subTest(source=bad_source), patch.object(GENERATOR, "read_json", side_effect=lambda path: altered if path == bad_source else original(path)):
                with self.assertRaises(ValueError):
                    GENERATOR.build_contract()
        for service, bad_url in (
            ("github", "https://user:password@github.com/owner/repo"),
            ("github", "https://github.com/owner/repo?token=private"),
            ("github", "https://github.com/owner/repo#private"),
            ("github", "https://github.com.attacker.invalid/owner/repo"),
            ("github", "http://github.com/owner/repo"),
            ("github", "https://github.com/owner/repo/releases"),
            ("curseforge", "https://www.curseforge.com/minecraft/mc-mods/font"),
            ("wago", "https://addons.wago.io/invalid-path/font"),
        ):
            altered = {"github": None, "curseforge": None, "wago": None, service: bad_url}
            with self.subTest(link=bad_url), patch.object(GENERATOR, "read_json", side_effect=lambda path: altered if path == "catalog/distribution.json" else original(path)):
                with self.assertRaises(ValueError):
                    GENERATOR.build_contract()

    def test_future_catalogue_obeys_shared_format_one_byte_and_count_bounds(self):
        original_json, original_bytes = GENERATOR.read_json, Path.read_bytes
        binary = original_bytes(ROOT / self.source["fonts"][0]["path"])

        def future_source(count=1, filename="future.ttf", name="Future Font", identity="future-font"):
            source = copy.deepcopy(self.source)
            source["retiredFonts"] = {}
            source["fonts"] = []
            for index in range(count):
                font = copy.deepcopy(self.source["fonts"][0])
                font.update(id=identity if count == 1 else "future-" + str(index),
                            name=name if count == 1 else "Future " + str(index),
                            path="fonts/" + (filename if count == 1 else "future-" + str(index) + ".ttf"))
                source["fonts"].append(font)
            return source

        def build_future(source):
            # Future imports legitimately update their receipt; bounds must hold
            # independently of today's exact reviewed inventory and asset names.
            receipt = copy.deepcopy(original_json("catalog/import-receipt.json"))
            receipt["fontCount"] = len(source["fonts"])
            without_ids = {**source, "fonts": [{k: v for k, v in font.items() if k != "id"} for font in source["fonts"]]}
            receipt["canonicalManifestSha256WithoutAddedIds"] = GENERATOR.sha(GENERATOR.canonical(without_ids))
            replacements = {ROOT / font["path"] for font in source["fonts"]}
            def read_json(path):
                if path == "catalog/additions.json": return {"schemaVersion": 1, "fonts": []}
                if path == "catalog/fonts.json": return source
                if path == "catalog/import-receipt.json": return receipt
                if path == "catalog/ui-coverage.json":
                    return {"japaneseExclusions": [], "punctuationMissing": {"U+00B7": [], "U+2026": []}}
                return original_json(path)
            def read_bytes(path):
                return binary if path in replacements else original_bytes(path)
            with patch.object(GENERATOR, "read_json", side_effect=read_json), patch.object(Path, "read_bytes", read_bytes):
                return GENERATOR.build_contract()

        for source in (
            future_source(count=0), future_source(count=257),
            future_source(filename="a" * 125 + ".ttf"),
            future_source(name="\u5b57" * 43),
            future_source(name="Future\x7fFont"),
        ):
            with self.subTest(count=len(source["fonts"]),
                              file_bytes=len(source["fonts"][0]["path"].removeprefix("fonts/").encode()) if source["fonts"] else 0,
                              name_bytes=len(source["fonts"][0]["name"].encode()) if source["fonts"] else 0):
                with self.assertRaises(ValueError): build_future(source)
        for source in (
            future_source(filename="a" * 124 + ".ttf", name="\u5b57" * 42 + "AB", identity="a" * 64),
            future_source(count=256),
        ):
            with self.subTest(valid_count=len(source["fonts"])):
                self.assertEqual(len(build_future(source)["fonts"]), len(source["fonts"]))

    def test_lua_api_snapshot_namespace_and_detached_provider_data(self):
        lua = shutil.which("lua5.1")
        self.assertIsNotNone(lua, "Lua 5.1 is required for the runtime contract test")
        revision = GENERATOR.provider_catalog(self.contract)["catalogRevision"]
        script = f'local expectedRevision = "{revision}"\n' + r'''
local checks = 0
local function check(value) checks = checks + 1; assert(value) end
local snapshot = assert(loadfile("consumer/AntraktFontCatalog.lua"))()
check(snapshot.formatMajor == 1 and #snapshot.fonts == 50)
check(_G.AntraktFontCatalog == nil and _G.AntraktFonts == nil)
local namespace = {}
local attached = assert(loadfile("consumer/AntraktFontCatalog.lua"))("Example", namespace)
check(namespace.AntraktFontCatalog == attached)
check(namespace.fontRuntime == nil)
local returned = assert(loadfile("AntraktFonts_Catalog.lua"))()
check(returned == nil)
local provider = _G.AntraktFonts.GetCatalog()
check(provider.formatMajor == 1 and provider.catalogRevision == expectedRevision)
check(provider.catalogRevision ~= snapshot.catalogRevision)
check(provider.messages == nil)
check(provider.baseline.id == snapshot.baseline.id and provider.baseline.sha256 == snapshot.baseline.sha256)
check(provider.baseline.path == "Interface\\AddOns\\AntraktFonts\\fonts\\AntraktUISans.ttf")
for index, font in ipairs(provider.fonts) do
    check(font.id == snapshot.fonts[index].id and font.path == snapshot.fonts[index].path)
    check(font.path:find("Interface\\AddOns\\AntraktFonts\\fonts\\", 1, true) == 1)
    check(font.japanese == snapshot.fonts[index].japanese)
    check(type(font.kana) == "boolean" and font.kana == snapshot.fonts[index].kana)
    if font.id == "source-han-sans-tw" or font.id == "source-han-serif-tw" then
        check(font.kana and not font.japanese)
    end
    for _, code in ipairs({"U+00B7", "U+2026"}) do
        check(type(font.punctuation[code]) == "boolean")
        check(font.punctuation[code] == snapshot.fonts[index].punctuation[code])
    end
end
check(snapshot.baseline.kana == true)
provider.fonts[1].name = "changed by a picker"
provider.fonts[1].aliases[1] = "changed alias"
provider.fonts[1].punctuation["U+00B7"] = nil
provider.baseline.path = "changed by a picker"
local fresh = _G.AntraktFonts.GetCatalog()
check(fresh.fonts[1].name ~= provider.fonts[1].name)
check(fresh.fonts[1].aliases[1] ~= provider.fonts[1].aliases[1])
check(type(fresh.fonts[1].punctuation["U+00B7"]) == "boolean")
check(fresh.baseline.path ~= provider.baseline.path)
check(snapshot.baseline.path == nil and snapshot.baseline.file == "AntraktUISans.ttf")
for _, link in pairs(snapshot.links) do check(type(link) == "string" and link:match("^https://")) end
check(snapshot.campaign == "shared-fonts-move-v1")
print("Lua catalogue contract: " .. checks .. " checks passed")
'''
        result = subprocess.run([lua, "-"], cwd=ROOT, input=script.encode(), capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertIn(b"checks passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
