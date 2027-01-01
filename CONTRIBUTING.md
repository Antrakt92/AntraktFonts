# Development

Run the complete local gate with:

```text
python scripts/check.py
```

The gate requires Python, the exact existing fontTools dependency in
`requirements-build.txt`, and Lua 5.1 (`lua5.1` and `luac5.1`). It checks source
hashes, generated contracts, font glyph coverage, deterministic baseline rebuilds,
actual bundled library behavior, the shared notice protocol, both package flavors
and Lua syntax. It installs nothing and invokes no hosted tests.

`python tools/generate.py --check` checks committed catalogue outputs without
changing them. See `catalog/README.md` for the API and portable consumer modules.
The [baseline recipe](baseline/README.md) builds Antrakt UI Sans. Both client
packages include its verified TTF and licenses. Consumers can use the installed
copy through the catalogue.

## Connecting another addon

The [integration quickstart](examples/README.md) explains ordinary LSM use and
an optional catalog reader. Its checked [independent example](examples/IndependentFonts.lua)
uses neither core addon nor the migration/notice modules. The local gate executes
that exact source through `tests/test_example_consumer.lua`; it is excluded from
installable provider archives. Your addon retains its own UI, preferences and
readable fallback.

## Local packages

`python scripts/package.py --flavor retail --version <reviewed-version>` builds
the Retail archive. Use `--flavor forever` for WoW Forever or `--flavor both` to
build both ZIPs from one source snapshot and report their SHA-256 digests
together. In `CHANGELOG.md`, put the current release heading directly below
`# Changelog`, separated by a blank line. The requested version must match
that heading. Select it from the full unreleased range before preparing a release.
Source TOCs retain `@project-version@`. The packager leaves source files untouched
and refuses to overwrite an archive. It stages the ZIP bytes before making each
file available under its final name. A repeated `--flavor both` run can reuse
an existing archive if it matches the rebuilt bytes exactly. If a paired build
fails during publication, any complete files already written stay in place.

For a release handoff, run the paired build from an export of the reviewed Git
commit. Record that commit's SHA alongside the build's JSON output.

Only exact runtime files, fonts, font/library license materials, the project
license, third-party notices and cumulative changelog are included. Each archive
contains one `AntraktFonts/AntraktFonts.toc`, selected for its client. Development
source, baseline inputs, portable consumer modules and test assets are excluded.

The tests reserve version `0.0.0` for disposable package fixtures. Local builds
and tests have no publication side effects.

## Publishing

1. Run the full local gate and complete native acceptance for the builds in the
   release. Tag the reviewed commit on `main` as `vMAJOR.MINOR.PATCH`.
2. Create a GitHub Release draft for the tag. Attach the ZIP for each client
   included in the release. A paired release must have both ZIPs before
   publication. Compare the draft asset names, sizes and SHA-256 digests with
   the local build receipt. Use the complete tagged changelog for the notes.
3. Publish the draft once. The
   [CurseForge workflow](.github/workflows/curseforge-release.yml) runs
   automatically on publication. It checks each ZIP's inventory and file bytes
   against the tag, then sends each client ZIP with the complete tagged
   changelog to CurseForge.
4. Record the workflow result and the CurseForge file ID for each accepted
   upload. Check public file metadata and compare the downloadable archives
   against the build receipts. If an upload outcome is uncertain, reconcile
   those records before attempting recovery.

## Native acceptance

Offline checks do not establish client loading or visual readability. Before
release, test the matching archive in each supported client with the provider
alone, each consumer, both consumers, and another shared-media addon loaded first.
Confirm the catalogue still works when every normal LSM name is already owned
by another addon and no new registration callback fires.

Check cold login, font selection and preview/cancel, reload, small font sizes,
outlines, mixed Latin/Cyrillic/Chinese/Korean text, CN/TW forms, and combat entry
and exit. Verify that removing the optional package preserves the user's choice
while the consumer uses its readable baseline. Never infer activation from file
existence or an offline SetFont mock.

Discover current client paths and retain installed-addon ownership before any
installation. Builds do not install files or launch the game. Any diagnostic
probe should use fixed sample text and log only sample IDs, font paths, sizes,
flags and application observations; never player names, item data or other
live gameplay text.
