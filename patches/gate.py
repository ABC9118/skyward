#!/usr/bin/env python3
"""Gate the display's three niceties off, so the panel is only ever drawn to.

Run from the repository root. Every replacement is asserted: a source that has
moved on makes this fail loudly instead of half applying.
"""

import pathlib
import sys

UI = pathlib.Path("crates/skyward/src/ui.rs")

EDITS = [
    (
        "const REST: Duration = Duration::from_secs(5);\n",
        "const REST: Duration = Duration::from_secs(5);\n"
        "\n"
        "/// Whether the display's niceties run: the three screens kept ready for a\n"
        "/// slide, the refresh switch to the panel's fastest, and the backlight's own\n"
        "/// writes. Off while the panel's driver is suspect: the pages still come up,\n"
        "/// lit at the level the bootloader left, and the frames still reach the panel.\n"
        "const DISPLAY_NICETIES: bool = false;\n",
    ),
    (
        "    fn show(&mut self, level: Option<f32>) -> Result<()> {\n"
        "        let raw = level.map_or(0,",
        "    fn show(&mut self, level: Option<f32>) -> Result<()> {\n"
        "        if !DISPLAY_NICETIES {\n"
        "            return Ok(());\n"
        "        }\n"
        "        let raw = level.map_or(0,",
    ),
    (
        "        // besides the panel's: made ready now, the first slide finds them so.\n"
        "        Canvas::keep_ready(w, h, 3);\n",
        "        // besides the panel's: made ready now, the first slide finds them so.\n"
        "        // Off while the panel's driver is suspect: three screens of this one\n"
        "        // come to 76 MiB of display memory, which it may not have to spare.\n"
        "        if DISPLAY_NICETIES {\n"
        "            Canvas::keep_ready(w, h, 3);\n"
        "        }\n",
    ),
    (
        "            // Lit, a panel that came on again switches to its fastest\n"
        "            // refresh.\n"
        "            self.surface.speed_up()?;\n",
        "            // Lit, a panel that came on again switches to its fastest\n"
        "            // refresh, where the panel's driver is trusted with the switch.\n"
        "            if DISPLAY_NICETIES {\n"
        "                self.surface.speed_up()?;\n"
        "            }\n",
    ),
]


def main() -> int:
    text = UI.read_text()
    for old, new in EDITS:
        count = text.count(old)
        if count != 1:
            print(f"refusing: found {count} of\n{old}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    UI.write_text(text)
    print(f"patched {UI}: {len(EDITS)} edits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
