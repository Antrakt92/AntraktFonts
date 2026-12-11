"""Verify that release assets carry the exact runtime bytes from the tag."""

from contextlib import nullcontext
import hashlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    import verify_release_assets as VERIFY


def archive(entries, *, mode=0o100644):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as output:
        for name, data in entries:
            member = ZipInfo(f"AntraktFonts/{name}")
            member.create_system, member.external_attr = 3, mode << 16
            output.writestr(member, data)
    return buffer.getvalue()


class ReleaseAssetTests(unittest.TestCase):
    def setUp(self):
        self.tag = "v1.2.3"
        self.entries = [("AntraktFonts.toc", b"toc"), ("AntraktFonts.lua", b"tagged runtime")]
        self.expected = archive(self.entries)

    def verify(self, actual, *, digest=None, filename="AntraktFonts-1.2.3-retail.zip"):
        release = {
            "draft": False, "tag_name": self.tag,
            "assets": [{
                "name": filename, "id": 123, "state": "uploaded", "size": len(actual),
                "digest": digest or "sha256:" + hashlib.sha256(actual).hexdigest(),
            }],
        }
        tagged_members = {"AntraktFonts/" + name: data for name, data in self.entries}
        with patch.object(VERIFY, "archive_inputs", return_value=nullcontext(({"retail": tagged_members}, {}))) as build:
            VERIFY.verify_release_assets(release, self.tag, lambda file_id: actual)
            build.assert_called_once_with(("retail",), "1.2.3")

    def test_equivalent_members_in_different_zip_order_pass(self):
        self.verify(archive(list(reversed(self.entries))))

    def test_asset_receipt_alone_cannot_bless_stale_runtime(self):
        with self.assertRaisesRegex(ValueError, "differs from tagged source"):
            self.verify(archive([self.entries[0], ("AntraktFonts.lua", b"stale runtime!")]))

    def test_different_file_inventory_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unexpected file inventory"):
            self.verify(archive(self.entries[:1]))

    def test_different_member_attributes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unexpected file attributes"):
            self.verify(archive(self.entries, mode=0o100755))

    def test_digest_must_match_event_asset(self):
        with self.assertRaisesRegex(ValueError, "does not match the GitHub release event"):
            self.verify(self.expected, digest="sha256:" + "0" * 64)
