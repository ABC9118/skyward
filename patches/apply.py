#!/usr/bin/env python3
"""The display fix, applied in place.

A panel that gives none of the properties NORMAL_MAX lists — as every panel
that is not Xiaomi's does — made normal_max() fail, Backlight::open() pass the
error on, and the recovery end before its first frame. With this, the slider
runs over the backlight's whole range instead.

Run from the repository root. Applying it twice is a no-op.
"""

import pathlib

UI = pathlib.Path("crates/skyward/src/ui.rs")
WORKFLOW = pathlib.Path(".github/workflows/caihong.yml")

MARK = "the slider runs to"

OLD = '        let top = normal_max(read("max_brightness")?)?;\n'
NEW = '''        let max = read("max_brightness")?;
        // The panel's normal maximum is a nicety, not a need: a panel whose
        // node gives none of the properties in NORMAL_MAX, as every panel
        // that is not Xiaomi's does, runs the slider over its whole range
        // instead, and the pages still come up. Were this fatal, the recovery
        // would end before it drew a single frame and init would start it
        // again, forever, with only the bootloader's backlight on the screen.
        let top = normal_max(max).unwrap_or_else(|e| {
            let _ = skyward_sys::kmsg(&format!("backlight: {e:#}; the slider runs to {max}"));
            max
        });
'''

DOC_OLD = "/// half of their range as the normal maximum they give.\nconst NORMAL_MAX"
DOC_NEW = """/// half of their range as the normal maximum they give.
///
/// A panel that gives none of these, as the OnePlus Pad Pro's CSOT NT36532
/// does — it has `qcom,mdss-dsi-bl-max-level` and `qcom,mdss-brightness-max-level`
/// and no `mi,` property at all — leaves the slider over the backlight's whole
/// range.
const NORMAL_MAX"""


def main() -> None:
    source = UI.read_text()
    if MARK in source:
        print("the fix is in already")
    else:
        if source.count(OLD) != 1:
            raise SystemExit("ui.rs has moved: the line to replace is not there once")
        source = source.replace(OLD, NEW)
        if source.count(DOC_OLD) != 1:
            raise SystemExit("ui.rs has moved: NORMAL_MAX's comment is not there once")
        source = source.replace(DOC_OLD, DOC_NEW)
        UI.write_text(source)
        print("ui.rs: the slider falls back to max_brightness")

    workflow = WORKFLOW.read_text()
    if '- "crates/**"' in workflow:
        print("caihong.yml: crates/** is in already")
    else:
        old = '    paths:\n      - "devices-local/**"\n'
        if workflow.count(old) != 1:
            raise SystemExit("caihong.yml has moved: its paths are not there once")
        WORKFLOW.write_text(
            workflow.replace(old, old + '      - "crates/**"\n')
        )
        print("caihong.yml: a change to the Rust code builds now")


if __name__ == "__main__":
    main()
