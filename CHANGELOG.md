# Changelog

## 1.3.2 - 15-Dec-2026 — Font notices and integration fixes

- Verify the Antrakt UI Sans attribution in both packages and link to its build recipe from the packaged notices.
- Fix the shared notice module so addons can register callbacks without providing a dismiss handler.
- Catch malformed translation placeholders before generating the shared messages.
- Clarify which addons can load without the font collection and how the integration example filters fonts.

## 1.3.1 - 11-Dec-2026 — Font catalog refresh

- Update the public catalog revision when its font data changes so compatible addons can refresh their cached choices, including Antrakt UI Sans.
- Update the integration example to reject malformed font IDs and duplicate display names while keeping the current selection.
- Verify Retail and Forever packages directly against the release source, including the bundled Antrakt UI Sans licenses.

## 1.3.0 - 10-Dec-2026 — Shared Antrakt UI Sans

- Include Antrakt UI Sans in the Retail and Forever packages so compatible addons can share one copy for multilingual text.
- Give addons access to the shared font through the catalog, with its stable font ID, file path and script coverage.

## 1.2.0 - 10-Dec-2026 — Separate kana coverage

- Report kana coverage separately from Japanese interface coverage so compatible addons can keep a selected font for kana and mixed-language text.
- Improve the integration example's font refresh and fix competing windows in the shared migration notice.

## 1.1.0 - 10-Dec-2026 — Japanese font recommendations and punctuation coverage

- Correct Japanese recommendations for Source Han Sans TW and Source Han Serif TW so pickers can avoid missing kanji in Japanese UI text.
- Add middle dot and ellipsis coverage to the shared catalog so addons can use readable replacements and keep the selected font.

## 1.0.3 - 02-Dec-2026 — Retail 12.1.7 compatibility

- Update Antrakt Fonts and the integration example for World of Warcraft: Midnight 12.1.7.

## 1.0.2 - 17-Nov-2026 — Retail and Forever packages

- Update the Forever name in the in-game AddOns list.
- Build both client archives from the same verified font and license files.

## 1.0.1 - 05-Nov-2026 — Shared downloads for both clients

- Add the CurseForge download link used by compatible addons.
- Provide a separate WoW Forever build alongside Retail: Midnight.
- Keep the same 46 fonts, names and file paths in both builds.

## 1.0.0 - 04-Nov-2026 — First shared font collection

- Provide a shared collection of 46 fonts for compatible World of Warcraft addons.
- Preserve each addon's own font settings and register fonts through LibSharedMedia.
- Include language coverage metadata for supporting addons.
- Install the collection once per game client and keep it enabled; choose fonts
  in the addon that uses them. The collection updates independently of its consumers.
- First release for Retail: Midnight. The separate Forever beta build remains
  in testing and is not included in this release.
- Thanks to [chenrylee](https://github.com/chenrylee) for suggesting a separate
  font package ([StatsPro #10](https://github.com/Antrakt92/StatsPro/issues/10)).
