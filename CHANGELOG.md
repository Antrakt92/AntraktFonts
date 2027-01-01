# Changelog

## 1.5.0 - 01-Jan-2027 — Keep your place in the font gallery

Select a search result in `/antraktfonts`, then click **x** to clear the search. The gallery takes you straight to the page containing your pick. Changing filters also keeps that font in **B** whenever it matches.

### Comparing fonts

- Both sides now shorten long samples together so you can compare the same text and digits at large sizes. The gallery keeps the word in your chosen language whenever it fits.
- If the font pinned as **A** lacks characters for a new language, the gallery explains what's missing and keeps the digits visible for comparison.
- **Preview only** marks the standalone gallery. The size buttons stop at 8 and 32, and the thick outline label **A++** has more room.

### Choosing a font in another addon

- A click while search results are changing can no longer pin or apply a font from the previous list. Repeated clicks on **Apply** won't submit the same choice twice.
- If another settings window can't open a comparison, your current one stays open. The picker also checks that the requested font file, size and outline actually loaded before you can apply the font.

### Addon compatibility

- Font searches and LibSharedMedia registration now share one internal catalog. The gallery skips a duplicate redraw when it opens. Existing font IDs, file paths and saved choices stay compatible.
- Addons get no matches for invalid filters. If no font covers the requested text, `ResolveFont` now returns an explicit `nil`.
- Release checks protect the original font IDs and the Antrakt UI Sans name. Both packages must match the version at the top of the changelog.

## 1.4.0 - 26-Dec-2026 — Font comparison, four new fonts and smarter language support

Type `/antraktfonts` outside combat to compare two fonts without changing your settings. The collection now includes 50 fonts, plus Antrakt UI Sans for multilingual text.

### Find and compare fonts

- Search by name and choose the language you want to display. The buttons stay in your game language. The sample follows your language choice when the font supports the text.
- Filter by style or by use. Try HUD for compact numbers, Timers for digits that stay the same width, Mono for tables, Headings for bold or decorative text, Captions for small labels, and Mixed for broader language coverage.
- Select a font, click **Set as A**, then pick another for **B**. Compare text, digits and percentages at sizes 8 to 32. Click the outline button to cycle through **A** (none), **A+** (thin) and **A++** (thick). These controls affect only the preview.
- **Recent** remembers up to eight fonts you pinned or applied during this session. Reloading the UI or logging out clears that list. **Favorites** shows the favorites supplied by the addon that opened the window.
- The standalone gallery leaves your settings alone. In addons that support the shared picker, Shift-click the font control or use its comparison menu entry and choose **Apply** to select B. **Close** cancels the comparison. Each addon keeps its own profiles, sizes and outlines.
- A delayed search update no longer resets the highlighted font. Long samples shorten to fit, and the preview retries a font that is still loading before marking it unavailable. Entering combat or closing the parent settings window cancels the comparison.

### Four new fonts with Cyrillic support

- **Noto Sans Condensed Bold** fits bold numbers into a narrow HUD.
- **PT Sans Caption** is designed for small labels and captions.
- **Orelega One** and **Yeseva One** give headings two new decorative styles.

### Languages and addon support

- Compatible addons can check the characters in a specific name or label and use a fallback for that text alone, keeping your saved font for the rest of the interface. The catalog reports support for punctuation and symbols such as arrows, check marks, the minus sign and the warning sign.
- The catalog adds digit measurements and style information to its language data. Of the 50 fonts, 39 cover the Russian alphabet, 27 have equal-width digits and 25 meet both conditions.
- Addon authors can filter fonts by language, sample text or purpose, resolve current and legacy file paths to stable IDs and open the shared comparison window.
- Existing font files, IDs, licenses and LibSharedMedia names are preserved. Improved ZIP compression keeps the extra download for this update to about 0.35 MiB per client compared with 1.3.2.

### Updating

Install the matching build for Retail 12.1.7 or WoW Forever 1.60.1. If the game was running during the update, restart it to pick up the new files. The gallery works on its own. In-addon comparisons and automatic fallback require a compatible version of the addon displaying the text.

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
