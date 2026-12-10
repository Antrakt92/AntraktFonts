"""Verify the baseline bytes and reproducible build metadata."""

import json
from pathlib import Path


ZIP_SIZE_FIELD = "fontOnlyZipBytes"


def invariant_metadata(receipt: object, label: str) -> str:
    size = receipt.get(ZIP_SIZE_FIELD) if isinstance(receipt, dict) else None
    if type(size) is not int or size <= 0:
        raise ValueError(f"Invalid compressed-size measurement in {label} baseline receipt")
    return json.dumps({key: value for key, value in receipt.items() if key != ZIP_SIZE_FIELD}, sort_keys=True)


def verify(data: bytes, report: dict, baseline: Path) -> None:
    if data != (baseline / "AntraktUISans.ttf").read_bytes():
        raise ValueError("Baseline differs from the committed generated asset")
    saved = json.loads((baseline / "build.json").read_text(encoding="utf-8"))
    # The compressor is selected by Python. The font and all other receipt
    # fields must match even when a different zlib produces a different size.
    if invariant_metadata(saved, "saved") != invariant_metadata(report, "fresh"):
        raise ValueError("Baseline receipt invariant fields differ from the fresh build")


def main() -> None:
    from build_baseline import BASELINE, build

    data, report = build()
    try:
        verify(data, report, BASELINE)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print("Baseline font and invariant build receipt verified")


if __name__ == "__main__":
    main()
