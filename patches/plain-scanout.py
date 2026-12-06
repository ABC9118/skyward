#!/usr/bin/env python3
"""Write frames into the buffer the display is already reading, and commit
nothing more.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

SURFACE = pathlib.Path("crates/skyward-ui/src/surface.rs")

CONST = """
/// Temporary, while the panel's driver is under question: a frame is written
/// into the buffer the first commit bound, and nothing more is committed. The
/// commit after that first one ends the phone inside the display driver's
/// blend setup (`_sde_crtc_blend_setup`); the panel scans out continuously, so
/// a buffer written where it reads shows as it is written.
const PLAIN_SCANOUT: bool = true;
"""

EDITS = [
    (
        SURFACE,
        "use crate::canvas::Canvas;\nuse anyhow::Result;\n",
        "use crate::canvas::Canvas;\nuse anyhow::Result;\n" + CONST,
    ),
    (
        SURFACE,
        "            let order = self.order;\n"
        "            let buf = &self.bufs[self.back];\n",
        "            // Temporary, with PLAIN_SCANOUT: the frame goes where the first\n"
        "            // commit put the planes, so it shows without another commit.\n"
        "            if PLAIN_SCANOUT {\n"
        "                self.back = 0;\n"
        "            }\n"
        "            let order = self.order;\n"
        "            let buf = &self.bufs[self.back];\n",
    ),
    (
        SURFACE,
        "            let mut req = atomic::AtomicModeReq::new();\n"
        "            for &(plane, fb_prop) in &self.planes {\n"
        "                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(buf.fb)));\n"
        "            }\n",
        "            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the\n"
        "            // frame already written above is what the panel shows.\n"
        "            if PLAIN_SCANOUT {\n"
        "                self.flipping = false;\n"
        "                return Ok(());\n"
        "            }\n"
        "            let mut req = atomic::AtomicModeReq::new();\n"
        "            for &(plane, fb_prop) in &self.planes {\n"
        "                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(buf.fb)));\n"
        "            }\n",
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
