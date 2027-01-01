# Shared font contract

`fonts.json` preserves the original font manifest and adds explicit immutable IDs.
The import receipt protects the reviewed original provenance; all 46 font binaries
are unchanged. The four additional static faces have their own source and
license records in `additions.json`. Font license hashes use the original contract's UTF-8/BOM-aware,
LF-normalized text policy. No runtime component fetches provenance URLs.

`ui-coverage.json` records reviewed coverage separately from the original
import. The catalogue tests verify its results against every bundled font's
Unicode character map.

`messages.json` owns the fixed `shared-fonts-move-v1` campaign and its 20 strings
in all 11 supported locales. `notLoaded` gives neutral AddOns-list/reload guidance
when the collection is not loaded, without asserting installation status.
`disabled` remains the explicit enable instruction. `enable`, `reloadRequired`,
`enableFailed`, and `reload` support consumer-owned, explicit button actions.
Only display `reloadRequired` after confirming the addon is enabled. Opening help never enables or reloads anything. An explicit enable click may
also reload the UI after verified enablement and saving; consumers can retain
a reload action for recovery if activation could not complete. The coordinator owns no action UI or addon-loading APIs.

`selectedMissing` takes one safe validated display name through `%s`. Optional `downloadReduction` takes one formatted measured
percentage (including its percent sign) through `%s`. Show it only when that
consumer's actual old/new release archives have a verified size comparison;
omit it when no measurement is available. Never substitute a guessed percentage.
`distribution.json` contains real public project links or null. Null means the
UI must show `linkUnavailable` instead of an active copy/download action when
download guidance applies. Ready, disabled and not-loaded presentations do not
offer a download or an unavailable-download message. Local
generation works before marketplace projects exist; no invented project IDs.

After a reviewed font change, run `python tools/measure.py` with the pinned fontTools
version. It derives Unicode coverage and metrics from the actual files and
keys `measurements.json` by binary digest. The test suite checks every decoded page
against the source cmap. The provider keeps these pages private.

Run `python tools/generate.py`, or `python tools/generate.py --check` for a
read-only exact-output check. The generator needs only Python's standard library
and checked local inputs. It does not rebuild the baseline or consult a sibling
checkout. Metadata objects must use unique JSON keys. Commit the generated
outputs together with their source catalogue snapshots.

## Provider API

For third-party addons, start with the [integration quickstart](../examples/README.md).
The installed provider loads its own `AntraktFonts_Catalog.lua` before its
registration module. Once present and loaded, it exposes:

```lua
local catalog = AntraktFonts.GetCatalog()
-- catalog.formatMajor == 1
-- catalog.catalogRevision is a deterministic SHA-256 digest of the API payload
-- catalog.fonts is an ordered array of detached records
-- catalog.baseline is the optional shared Antrakt UI Sans record
```

`catalog.baseline.path` resolves to the provider's installed copy. Addons can use
it for text that needs broader character coverage. Older providers omit the
record. Keep the client's font available as a fallback if the record is missing
or the game cannot apply its font.

Each record has `id`, ordinary unprefixed `name`, `file`, canonical `path`,
declared `sha256`, six explicit glyph booleans, and exact legacy-path `aliases`.
Optional `latinLocales` is a locale-to-true map for printable ASCII and the
locale's tested accented letters. Check punctuation separately. Optional
`region` preserves the original CN/TW picker rule. IDs do not change when
display names change. Alias
matching requires a complete normalized path, never a basename or a same-name
third-party LSM entry. Hashes are build/package evidence, not a Lua claim that
the game has hashed or successfully applied a file.

The optional boolean `kana` reports coverage of the tested ordinary hiragana
and katakana ranges. Older catalogues can omit it. `japanese` also requires the
common Japanese UI characters tested by the project, including kanji such as
内, 応 and 録. Use `japanese` when recommending a face for Japanese UI copy, and
check your own strings and regional glyph forms when selecting a face.

The optional `punctuation` map records booleans for `"U+00B7"` (middle dot)
and `"U+2026"` (ellipsis), as well as – — − → ↑ ↓ × • ⚠ ✓ № ∞ ★. A `false` means the file lacks that glyph. An absent
map or entry means coverage is unknown, including when reading older catalogues.
Use your renderer's fallback or a readable replacement such as `|` or `...`
when coverage is missing.

Format 1 permits 1–256 records. IDs are lowercase ASCII alphanumeric groups
separated by single hyphens, with at most 64 bytes total. Filenames are ASCII
and at most 128 bytes. Display names are unique in the catalogue and use at most
128 UTF-8 bytes. ASCII control characters are forbidden. The generator enforces
these rules before producing a catalogue for independently updated consumers.

Keep published IDs and canonical filenames stable across compatible updates.
Consumers may save a complete path without saving a font ID; an older snapshot
cannot recover a renamed path for a face added after that snapshot was shipped.
Update the binary at its existing path, or introduce a new face at a new path.
Changing or retiring a published path requires a separately reviewed compatibility
and migration change rather than routine file cleanup.

The API returns detached tables so callers cannot modify another consumer's
catalogue. Actual LSM registration and existence/application checks are separate.
Consumers validate bounded fields and formatMajor, coalesce cache refreshes on
revision changes, and retain their preferences if the provider is unavailable
or incompatible. Normal LSM names never override an existing registration.
Compatibility is based on `formatMajor`. The provider's `catalogRevision`
identifies its public payload, including the baseline record.
Use it to invalidate cached catalogues when the provider data changes. A newer
compatible catalogue can add faces independently.

## Finding and comparing fonts

Check for each optional function before calling it on an older provider.
Calls use dot syntax. These methods take a stable ID or a complete known path.

- `GetFontID(value)` returns a stable ID or nil. `SupportsLocale(value, locale)`
  checks the reviewed UI corpus and regional preference, with enGB treated as enUS.
- `SupportsText(value, text)` returns true for covered plain UTF-8, or false and
  the first missing Unicode scalar. Tabs and line breaks are ignored. Unknown
  faces, inaccessible values, masked names, invalid UTF-8 and strings longer
  than 4096 bytes give nil. Pass only ordinary, readable, unformatted text.
  Character coverage cannot predict shaping, font loading or final rendering.
- `ResolveFont(preferred, text, locale)` returns the path and ID of the first
  suitable face, checking the preference, Antrakt UI Sans, then catalog order.
  Locale is optional. On nil, use your own readable fallback. Verify the file
  with your renderer and keep the original preference for the next label.
- `FindFonts(locale, role, sample, query)` returns an array of IDs, including
  the baseline when eligible. Each filter is optional. Search uses literal
  text in the ID or display name, ignoring ASCII case (up to 128 bytes).
  Use it when opening or filtering a menu, away from per-frame rendering.

The optional `traits` table includes `style` (sans, serif, mono or display),
`bold` (weight at least 700), `caption` (curated small-text choices),
`equalDigits`, `digitWidth` (mean advance in thousandths of an em) and
`fullHangul` (all modern precomposed Hangul syllables). The `mono` filter
requires a single advance for printable ASCII. `timer` selects equal-width
digits, `hud` additionally limits digit width to 560 and excludes display faces.
`heading` selects bold or display faces. `mixed` selects Latin and Cyrillic
plus Chinese UI coverage or full Hangul. Other roles are `all`, `caption`,
`bold` and the style names. Always test your actual text and layout.

`OpenPicker(options)` needs a visible `owner` frame outside combat. Supply
`locale`, `selected`, `size`, `flags` and an optional `choices` array of IDs,
paths or records with `id` or `path` and an optional `favorite` boolean. The
window uses the client language for controls and the supplied locale for
samples. A successful open returns true. If the owner's visibility or scale
cannot be read, the call returns false and leaves any open comparison intact.
Without `onSelect` the picker is read-only. When supplied,
`onSelect(path, id, name)` must recheck the active
profile and allowed choices, apply through the host's normal selection logic
and return true on success. A hidden owner or combat entry cancels the picker.
`PickerHint(locale)` supplies the Shift-click hint for hosts using that gesture.

## Optional migration utilities

The consumer snapshot and notice coordinator below support migration in existing
consumers such as StatsPro and DoYouNeedIt. They are not required for either the
standard LSM route or an independent `GetCatalog()` reader. Third-party authors
do not need to copy these utilities or the baseline to use the collection.

### Consumer snapshot

Copy `consumer/AntraktFontCatalog.lua` unchanged into each consumer. It attaches
to `namespace.AntraktFontCatalog` from `local _, namespace = ...` and returns
the same table for standalone fixtures. It creates no global snapshot and does
not assign `fontRuntime`. It contains provider metadata plus `retiredFonts`,
`baseline`, `campaign`, `messages`, and nullable `links`.

The snapshot and `consumer/files.json` share a `catalogRevision` that identifies
the full migration snapshot. The running provider has its own revision for
the data returned by `GetCatalog()`.

`baseline.file` is only `AntraktUISans.ttf`; the consumer resolves its own
`Interface/AddOns/<consumer>/fonts/` path, independently of the optional provider.
Its exact hash is pinned. It declares script coverage, not every Unicode glyph.
Ship the baseline's NOTICE and all baseline license materials too.

`consumer/AntraktFontNotice.lua` is the separately owned shared campaign-state
coordinator. The generator reads but never rewrites it. `consumer/files.json`
pins both portable module hashes and the baseline identity. Consumers copy and
check those bytes; they keep private UI adapters and SavedVariables ownership.
The snapshot does not implement UI, profile migration or notice persistence.

Register each consumer with its own campaign state and `canShow`, `show`,
and `acknowledge` callbacks. Supply `dismiss` when the coordinator can hide
the host's visible window. The host should keep the window hidden through
cleanup and signal its usual OnHide suspension. `RequestShow()` checks for
a pending automatic notice. `RequestInfo(owner)` explicitly opens contextual help through
the same ownership token, including for fresh or acknowledged accounts. Opening
or hiding a window never acknowledges it. An explicit confirmation persists each
participant's own data; failed writes may retry on a later normal lifecycle event.
Manual contextual requests still honor combat gates and existing modal ownership.
Existing accounts receive the migration explanation once, including when the
collection is already compatible and available. Fresh installations do not need
an automatic migration notice. Keep the same campaign and preserve confirmed
acknowledgements so later updates do not repeat it. Provider readiness alone does
not acknowledge the explanation; only an actual user confirmation seeds shared
acknowledgement.

Verification:

```text
python tools/generate.py --check
python -m unittest discover -s tests -p test_catalog.py -v
lua5.1 tests/test_notice.lua
luac5.1 -p AntraktFonts_Catalog.lua consumer/AntraktFontCatalog.lua
```

No marketplace publication, client activation or native visual acceptance is
established by these offline contract checks.
