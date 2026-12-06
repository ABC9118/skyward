#!/usr/bin/env python3
"""Hold the pages before their first frame until the shell says go, and take
the three-minute still back out.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

UI = pathlib.Path("crates/skyward/src/ui.rs")
MAIN = pathlib.Path("crates/skyward/src/main.rs")

GATE = '''        // Temporary, with DIAGNOSE: the pages hold before their first frame
        // until the shell says go, and the first frame that gets through says
        // so.
        if DIAGNOSE && !std::path::Path::new(DIAGNOSE_GATE).exists() {
            skyward_sys::kmsg(&format!("diag: the pages hold for {DIAGNOSE_GATE}"))?;
            while !std::path::Path::new(DIAGNOSE_GATE).exists() {
                std::thread::sleep(std::time::Duration::from_millis(200));
            }
            skyward_sys::kmsg("diag: the gate is open")?;
        }
        let (lit, shown) = self.show(now)?;
        if DIAGNOSE {
            static FIRST: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(true);
            if FIRST.swap(false, std::sync::atomic::Ordering::Relaxed) {
                skyward_sys::kmsg("diag: the first frame is on its way")?;
            }
        }
'''

EDITS = [
    (
        UI,
        "const DISPLAY_NICETIES: bool = false;\n",
        "const DISPLAY_NICETIES: bool = false;\n"
        "\n"
        "/// While the panel's driver is under question: the pages hold before the frame\n"
        "/// they were about to draw until the shell makes `DIAGNOSE_GATE`, so the frame\n"
        "/// that may end the phone is watched as it happens. Off for a recovery that\n"
        "/// gets on with it.\n"
        "const DIAGNOSE: bool = true;\n"
        "const DIAGNOSE_GATE: &str = \"/skyward/run/go\";\n",
    ),
    (
        UI,
        "        let (lit, shown) = self.show(now)?;\n",
        GATE,
    ),
    (
        MAIN,
        "const DIAGNOSE_PARK_SECS: u64 = 180;\n",
        "const DIAGNOSE_PARK_SECS: u64 = 0;\n",
    ),
]


def main() -> int:
    texts = {path: path.read_text() for path, _, _ in EDITS}
    for path, old, new in EDITS:
        count = texts[path].count(old)
        if count != 1:
            print(f"refusing: found {count} of\n{old}", file=sys.stderr)
            return 1
        texts[path] = texts[path].replace(old, new)
    for path, text in texts.items():
        path.write_text(text)
    print(f"patched {len(EDITS)} edits in {len(texts)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
