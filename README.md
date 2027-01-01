<p align="center">
  <img src="media/antrakt-fonts-icon.png" alt="Antrakt Fonts logo" width="112" height="112">
</p>

<h1 align="center">Antrakt Fonts</h1>

<p align="center">
  50 fonts. One collection for your WoW addons.
</p>

<p align="center">
  <a href="#installation">Installation</a>
  · <a href="#fonts">Fonts</a>
  · <a href="#questions-or-problems">Help</a>
</p>

50 fonts for World of Warcraft addons, shared through LibSharedMedia.
Install the collection once per game client, then choose a font in your addon's
settings. Each addon keeps its own font, size and profile.

The fonts used to be bundled with StatsPro and Do You Need It? Keeping them in
one package makes regular addon downloads smaller and lets other addons use
the same collection.

**[Available on CurseForge for Retail: Midnight and WoW Forever](https://www.curseforge.com/wow/addons/antrakt-fonts).** Each client has its own build.

<p align="center">
  <img src="media/font-picker.png" alt="Shared fonts in the StatsPro font picker" width="641">
</p>

*The collection in StatsPro. Fonts are selected in the addon that uses them.*

## Installation

Install [Antrakt Fonts on CurseForge](https://www.curseforge.com/wow/addons/antrakt-fonts)
for **Retail: Midnight** or **WoW Forever**. Choose the matching build in the
project's Files tab or use the CurseForge app for that game client.

For a manual install:

1. Download the Retail or Forever ZIP from the CurseForge Files tab or the
   [latest GitHub release](https://github.com/Antrakt92/AntraktFonts/releases/latest).
2. Extract its `AntraktFonts` folder into that client's `Interface/AddOns` folder.
3. Keep **Antrakt Fonts** enabled in the game's AddOns list, then choose a font
   in your addon's settings.

A newly installed addon may need a game restart to appear. GitHub source-code
ZIPs are not installable packages.

<p align="center">
  <img src="media/addon-list.png" alt="Antrakt Fonts enabled under Antrakt92 in the AddOns list" width="412">
</p>

CurseForge can install the matching collection automatically when an addon
declares it as a required download. One copy serves both addons in the same
client. For manual ZIP or Wago installs, install the collection separately.
StatsPro can still use the game's fonts without the collection. Do You Need It?
requires Antrakt Fonts to be installed and enabled before it can load.

## Compare two fonts

Type `/antraktfonts` out of combat to browse without changing your settings.
Search by name, choose a language and try a filter such as **HUD**, **Timers**
or **Headings**. Select a font, click **Set as A**, then pick another for **B**.
Click **x** to clear the search. If you picked a result, the gallery returns
to that font's page. If the pinned font lacks characters in the new language
sample, you can still compare the digits.
Use **−** and **+** to adjust the preview size and **A / A+ / A++** to cycle
through outlines. **Recent** keeps up to eight pinned or applied fonts until
your next UI reload or logout.

To use a font, open the settings of the addon that draws the text. If its
font control offers Shift-click, you can compare its choices there and click
**Apply** to select B. The addon keeps its own size, outline, favorites and
profile. **Close** leaves the selection alone. The gallery never replaces
the game's fonts.

## Fonts

Try Noto Sans Condensed Bold for a narrow HUD, PT Sans Caption for small
labels, or Orelega One and Yeseva One for headings. All four include Cyrillic.
The collection also includes DejaVu, Fira Sans, Hack, PT Sans and Source Han.
There are fonts for Latin, Cyrillic, Chinese, Japanese and Korean text, but
character support varies by font. Addons can use the included language metadata
to show suitable choices.

Antrakt UI Sans is also included as a shared fallback for addons that display
mixed-language text, including LFG Party Finder.

Both client builds use the same fonts and file paths, with different client
metadata. Font updates are separate from updates to the addons that use them.

## Questions or problems?

[Open an issue](https://github.com/Antrakt92/AntraktFonts/issues) if something
isn't working. If you'd like to use the collection in your own addon, see the
[examples](examples/README.md).

Thanks to [chenrylee](https://github.com/chenrylee) for the idea to move fonts
into a separate package ([StatsPro #10](https://github.com/Antrakt92/StatsPro/issues/10)).

Fonts and libraries keep their own licenses. See the
[credits and licenses](THIRD-PARTY-NOTICES.md) for details. The
[project license](LICENSE) covers the original code.

Development instructions are in [CONTRIBUTING.md](CONTRIBUTING.md); API details
are in [catalog/README.md](catalog/README.md).
