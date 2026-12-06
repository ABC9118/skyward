#!/usr/bin/env python3
"""Hold the recovery still for three minutes before the pages come up, and put
the panel's own description where a shell can read it.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

MAIN = pathlib.Path("crates/skyward/src/main.rs")

PARK = '''        // While the panel's driver is under question: say what the panel says
        // about itself, where the shell can read it, and then wait still, so
        // that the kernel's log can be read on a live one before the pages
        // come up and, maybe, end.
        #[cfg(target_os = "android")]
        if DIAGNOSE_PARK_SECS > 0 {
            match skyward_ui::surface::kms::KmsSurface::report("/dev/dri/card0") {
                Ok(text) => {
                    let path = Path::new(skyward_sys::RUN).join("kms.txt");
                    std::fs::write(&path, &text).with_context(|| format!("write {}", path.display()))?;
                    skyward_sys::kmsg(&format!("diag: the panel describes itself in {}", path.display()))?;
                }
                Err(e) => skyward_sys::kmsg(&format!("diag: the panel will not describe itself: {e:#}"))?,
            }
            skyward_sys::kmsg(&format!("diag: still for {DIAGNOSE_PARK_SECS} s, the pages wait"))?;
            std::thread::sleep(std::time::Duration::from_secs(DIAGNOSE_PARK_SECS));
            skyward_sys::kmsg("diag: the pages come up")?;
        }
'''

EDITS = [
    (
        "/// The recovery service. Its own folder is made and its log kept there from\n",
        "/// Seconds the recovery waits, still and silent, before bringing the pages up,\n"
        "/// so that the panel can be described and the kernel's log read on a live one.\n"
        "/// Zero for a recovery that gets on with it.\n"
        "const DIAGNOSE_PARK_SECS: u64 = 180;\n"
        "\n"
        "/// The recovery service. Its own folder is made and its log kept there from\n",
    ),
    (
        "        if !request.unknown.is_empty() {\n"
        "            skyward_sys::kmsg(&format!(\"misc arguments this recovery does not know: {:?}\", request.unknown))?;\n"
        "        }\n",
        "        if !request.unknown.is_empty() {\n"
        "            skyward_sys::kmsg(&format!(\"misc arguments this recovery does not know: {:?}\", request.unknown))?;\n"
        "        }\n"
        + PARK,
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
