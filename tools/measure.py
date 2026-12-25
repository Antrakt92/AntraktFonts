"""Measure static faces once. Normal packaging uses the checked-in JSON, not fontTools."""
import argparse
import hashlib
import json
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "catalog/measurements.json"
SERIF = {"dejavu-serif", "gentium", "liberation-serif", "old-standard-tt", "pt-serif", "pt-serif-bold",
         "source-han-serif-cn", "source-han-serif-tw", "sawarabi-mincho", "zcool-xiaowei"}
DISPLAY = {"audiowide", "black-ops-one", "bangers", "special-elite", "russo-one", "ruslan-display",
           "marmelad", "philosopher", "lobster", "bad-script", "neucha", "nanum-pen-script",
           "ma-shan-zheng", "do-hyeon", "orelega-one", "yeseva-one"}
CAPTION = {"pt-sans-caption", "pt-sans", "dejavu-sans", "noto-sans", "antrakt-ui-sans"}


def measure(path, identity):
    with TTFont(path, lazy=True) as font:
        cmap = font.getBestCmap()
        pages = {}
        for code in cmap:
            page, offset = divmod(code, 256)
            pages[page] = pages.get(page, 0) | 1 << offset
        digits = [font["hmtx"][cmap[ord(d)]][0] for d in "0123456789"]
        advance = round(1000 * sum(digits) / (10 * font["head"].unitsPerEm))
        mono = all(c in cmap and font["hmtx"][cmap[c]][0] == digits[0] for c in range(32, 127))
        style = "mono" if mono else "serif" if identity in SERIF else "display" if identity in DISPLAY else "sans"
        return {
            "traits": {
                "style": style,
                "equalDigits": len(set(digits)) == 1,
                "digitWidth": advance,
                "bold": font["OS/2"].usWeightClass >= 700,
                "caption": identity in CAPTION,
                "fullHangul": all(code in cmap for code in range(0xAC00, 0xD7A4)),
            },
            # Little-endian nibbles. Identical 256-codepoint pages share a Lua string.
            "pages": {str(n): f"{bits:064x}"[::-1] for n, bits in sorted(pages.items())},
        }


def render():
    faces = [row for manifest in ("fonts", "additions")
             for row in json.loads((ROOT / f"catalog/{manifest}.json").read_bytes())["fonts"]]
    faces.append({"path": "baseline/AntraktUISans.ttf", "id": "antrakt-ui-sans"})
    result = {}
    for face in faces:
        path = ROOT / face["path"]
        result[hashlib.sha256(path.read_bytes()).hexdigest()] = measure(path, face["id"])
    return (json.dumps(result, indent=2) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = render()
    if args.check:
        if data != OUT.read_bytes():
            raise SystemExit("Font measurements differ from shipped files")
    else:
        OUT.write_bytes(data)
