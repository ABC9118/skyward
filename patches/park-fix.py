#!/usr/bin/env python3
"""Call the panel's report where it actually lives: a function of the module,
not of the surface.

Run from the repository root. The replacement is asserted.
"""

import pathlib
import sys

MAIN = pathlib.Path("crates/skyward/src/main.rs")

EDITS = [
    (
        'skyward_ui::surface::kms::KmsSurface::report("/dev/dri/card0")',
        'skyward_ui::surface::kms::report("/dev/dri/card0")',
    ),
]


def main() -> int:
    text = MAIN.read_text()
    for old, new in EDITS:
        count = text.count(old)
        if count != 1:
            print(f"refusing: found {count} of\n{old}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    MAIN.write_text(text)
    print(f"patched {MAIN}: {len(EDITS)} edits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
