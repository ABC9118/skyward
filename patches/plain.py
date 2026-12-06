#!/usr/bin/env python3
"""Drive the panel at 60 Hz, the mode the boot splash already runs in.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

SURFACE = pathlib.Path("crates/skyward-ui/src/surface.rs")

EDITS = [
    (
        "            // The fastest refresh at the preferred size, the first listed among\n"
        "            // equals: Android scrolls at it, and the 13 Ultra's touch reports\n"
        "            // come at the same 120 Hz.\n"
        "            let mode = *conn\n"
        "                .modes()\n"
        "                .iter()\n"
        "                .filter(|m| m.size() == preferred.size())\n"
        "                .rev()\n"
        "                .max_by_key(|m| m.vrefresh())\n"
        "                .expect(\"the preferred mode itself has the preferred size\");\n",
        "            // The refresh nearest 60 Hz at the preferred size. Android\n"
        "            // scrolls at the panel's fastest, and the 13 Ultra's touch\n"
        "            // reports come at its 120 Hz, but the fastest mode is the one\n"
        "            // the OnePlus Pad Pro's dual-DSC merge would have to be set up\n"
        "            // for, and a frame on it leaves the panel showing noise before\n"
        "            // the watchdog resets the phone. 60 Hz is the refresh the boot\n"
        "            // splash already runs in.\n"
        "            let mode = *conn\n"
        "                .modes()\n"
        "                .iter()\n"
        "                .filter(|m| m.size() == preferred.size())\n"
        "                .min_by_key(|m| m.vrefresh().abs_diff(60))\n"
        "                .expect(\"the preferred mode itself has the preferred size\");\n",
    ),
    (
        "            let first = card.create_property_blob(preferred).context(\"create mode blob\")?;\n",
        "            // One mode throughout: the chosen one, not the panel's preferred,\n"
        "            // so the planes, the strips and the mode the CRTC takes agree.\n"
        "            let first = blob;\n",
    ),
]


def main() -> int:
    text = SURFACE.read_text()
    for old, new in EDITS:
        count = text.count(old)
        if count != 1:
            print(f"refusing: found {count} of\n{old}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    SURFACE.write_text(text)
    print(f"patched {SURFACE}: {len(EDITS)} edits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
