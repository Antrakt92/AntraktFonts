"""Verify GitHub release ZIPs against the checked-out tag before upload."""

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile

from package import FLAVORS, MEMBER_ATTRIBUTES, MEMBER_SYSTEM, archive_inputs, validate_version


def verify_release_assets(release, tag, download):
    version = tag.removeprefix("v")
    validate_version(version)
    if tag != f"v{version}" or release["tag_name"] != tag or release["draft"]:
        raise ValueError("Expected the published release for the checked-out tag")
    client_by_name = {f"AntraktFonts-{version}-{client}.zip": client for client in FLAVORS}
    assets = [asset for asset in release["assets"] if asset["name"].lower().endswith(".zip")]
    names = {asset["name"] for asset in assets}
    if not names or len(names) != len(assets) or not names <= client_by_name.keys():
        raise ValueError("GitHub release contains unexpected or duplicate ZIP assets")

    clients = tuple(client_by_name[asset["name"]] for asset in assets)
    with archive_inputs(clients, version) as (expected, _):
        for asset, client in zip(assets, clients):
            name, file_id = asset["name"], asset["id"]
            if asset["state"] != "uploaded" or type(file_id) is not int or file_id <= 0:
                raise ValueError(f"GitHub release asset is not ready: {name}")
            data = download(file_id)
            digest = "sha256:" + hashlib.sha256(data).hexdigest()
            if len(data) != asset["size"] or digest != asset["digest"]:
                raise ValueError(f"{name} does not match the GitHub release event")
            # Compare uncompressed members so build-machine zlib differences are harmless.
            with ZipFile(io.BytesIO(data)) as uploaded:
                if sorted(entry.orig_filename for entry in uploaded.infolist()) != sorted(expected[client]):
                    raise ValueError(f"{name} has unexpected file inventory")
                for member, tagged_bytes in expected[client].items():
                    received = uploaded.getinfo(member)
                    if (received.create_system, received.external_attr) != (MEMBER_SYSTEM, MEMBER_ATTRIBUTES):
                        raise ValueError(f"{name}/{member} has unexpected file attributes")
                    if received.file_size != len(tagged_bytes) or uploaded.read(received) != tagged_bytes:
                        raise ValueError(f"{name}/{member} differs from tagged source")
    for asset in assets:
        name = asset["name"]
        print(f"Verified tagged source and release digest for {name}")


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    release = event["release"]
    tag = release["tag_name"]
    if event["action"] != "published" or os.environ["GITHUB_REF"] != f"refs/tags/{tag}":
        raise ValueError("Expected a GitHub Release publication")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if head != os.environ["GITHUB_SHA"]:
        raise ValueError("Checkout does not match the GitHub release event")
    repository = os.environ["GITHUB_REPOSITORY"]

    def download(file_id):
        return subprocess.check_output([
            "gh", "api", "-H", "Accept: application/octet-stream",
            f"repos/{repository}/releases/assets/{file_id}",
        ])

    verify_release_assets(release, tag, download)


if __name__ == "__main__":
    main()
