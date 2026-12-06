#!/usr/bin/env python3
"""Turn the touch panel's frame onto the display's, keep the panel lit, and
stop holding for the gate.

The panel reports along its own sides — 2120 by 3000, the short side first on
this phone — while the pages are scanned out 3000 by 2120. Touched at the
display's top left corner it reports (20579, 360) of (21199, 29999); at the
bottom right, (279, 29370). That is the frame turned a quarter and mirrored
once, which `rotate = 90` says.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

CONFIG = pathlib.Path("crates/skyward-config/src/lib.rs")
INPUT = pathlib.Path("crates/skyward/src/input.rs")
UI = pathlib.Path("crates/skyward/src/ui.rs")
TOML = pathlib.Path("devices-local/caihong.toml")

EDITS = [
    # The device description may say how the panel's frame sits.
    (
        CONFIG,
        "    /// What is written once the touchscreen's input device has appeared,\n"
        "    /// each value to its file: the driver makes that device as the last\n"
        "    /// step of starting the controller.\n"
        "    #[serde(default)]\n"
        "    pub writes: Vec<Write>,\n"
        "}\n",
        "    /// What is written once the touchscreen's input device has appeared,\n"
        "    /// each value to its file: the driver makes that device as the last\n"
        "    /// step of starting the controller.\n"
        "    #[serde(default)]\n"
        "    pub writes: Vec<Write>,\n"
        "    /// How the panel's own frame sits against the display's: a panel\n"
        "    /// reports along the sides it was made with, which are the display's\n"
        "    /// height and width when the frame is turned a quarter. Degrees the\n"
        "    /// frame is turned, one of 0, 90, 180, 270.\n"
        "    #[serde(default)]\n"
        "    pub rotate: u16,\n"
        "    /// Whether the turned frame is then mirrored across the display's\n"
        "    /// vertical axis.\n"
        "    #[serde(default, rename = \"flip-x\")]\n"
        "    pub flip_x: bool,\n"
        "    /// Whether the turned frame is then mirrored across the display's\n"
        "    /// horizontal axis.\n"
        "    #[serde(default, rename = \"flip-y\")]\n"
        "    pub flip_y: bool,\n"
        "}\n",
    ),
    # The panel keeps the turn the description gave it.
    (
        INPUT,
        "    y_range: (i32, i32),\n",
        "    y_range: (i32, i32),\n"
        "    /// How the panel's own frame sits against the display's: degrees the\n"
        "    /// frame is turned, then whether each axis of the turn is mirrored.\n"
        "    tilt: (u16, bool, bool),\n",
    ),
    (
        INPUT,
        "    fn new(path: PathBuf, dev: RawDevice) -> Result<Self> {\n",
        "    fn new(path: PathBuf, dev: RawDevice, tilt: (u16, bool, bool)) -> Result<Self> {\n",
    ),
    (
        INPUT,
        "        let mut panel =\n"
        "            Panel { dev, path, x_range, y_range, slots, slot: 0, down: false, was_down: false, raw: (0, 0), moved: false, dropped: false };\n",
        "        let mut panel = Panel {\n"
        "            dev,\n"
        "            path,\n"
        "            x_range,\n"
        "            y_range,\n"
        "            tilt,\n"
        "            slots,\n"
        "            slot: 0,\n"
        "            down: false,\n"
        "            was_down: false,\n"
        "            raw: (0, 0),\n"
        "            moved: false,\n"
        "            dropped: false,\n"
        "        };\n",
    ),
    # Each axis of the panel's frame first, 0 to 1, then turned and mirrored.
    (
        INPUT,
        "                    let span = |r: (i32, i32)| (r.1 - r.0).max(1) as f32;\n"
        "                    let x = (self.raw.0 - self.x_range.0) as f32 / span(self.x_range) * w;\n"
        "                    let y = (self.raw.1 - self.y_range.0) as f32 / span(self.y_range) * h;\n",
        "                    let span = |r: (i32, i32)| (r.1 - r.0).max(1) as f32;\n"
        "                    let nx = (self.raw.0 - self.x_range.0) as f32 / span(self.x_range);\n"
        "                    let ny = (self.raw.1 - self.y_range.0) as f32 / span(self.y_range);\n"
        "                    let (nx, ny) = match self.tilt.0 % 360 {\n"
        "                        90 => (ny, 1.0 - nx),\n"
        "                        180 => (1.0 - nx, 1.0 - ny),\n"
        "                        270 => (1.0 - ny, nx),\n"
        "                        _ => (nx, ny),\n"
        "                    };\n"
        "                    let x = if self.tilt.1 { 1.0 - nx } else { nx } * w;\n"
        "                    let y = if self.tilt.2 { 1.0 - ny } else { ny } * h;\n",
    ),
    # The device description reaches the panel.
    (
        INPUT,
        "    touch_writes: Vec<Write>,\n    w: f32,\n    h: f32,\n}\n",
        "    touch_writes: Vec<Write>,\n"
        "    /// How the panel's own frame sits against the display's, from the\n"
        "    /// device description.\n"
        "    tilt: (u16, bool, bool),\n"
        "    w: f32,\n"
        "    h: f32,\n}\n",
    ),
    (
        INPUT,
        "    pub fn open(w: u32, h: u32, touch_writes: Vec<Write>) -> Result<Self> {\n",
        "    pub fn open(w: u32, h: u32, touch: skyward_config::Touch) -> Result<Self> {\n"
        "        let tilt = (touch.rotate, touch.flip_x, touch.flip_y);\n"
        "        let touch_writes = touch.writes;\n",
    ),
    (
        INPUT,
        "            touch_writes,\n            w: w as f32,\n",
        "            touch_writes,\n            tilt,\n            w: w as f32,\n",
    ),
    (
        INPUT,
        "                self.panel = Some(Panel::new(path, dev)?);\n",
        "                self.panel = Some(Panel::new(path, dev, self.tilt)?);\n",
    ),
    # The pages keep the panel lit, and the gate goes.
    (
        UI,
        "        let inputs = Inputs::open(w, h, cfg.touch.writes.clone())?;\n",
        "        let inputs = Inputs::open(w, h, cfg.touch.clone())?;\n",
    ),
    (
        UI,
        "const DISPLAY_NICETIES: bool = false;\n",
        "const DISPLAY_NICETIES: bool = false;\n"
        "\n"
        "/// Whether the pages keep the panel lit for as long as they run, whatever\n"
        "/// the screen-off setting says. On while the panel's driver is under\n"
        "/// question: the frames are written where the panel reads them and nothing\n"
        "/// is committed, so a screen that goes dark cannot be lit again — the pages\n"
        "/// would come up, go dark a couple of minutes later, and stay dark.\n"
        "const KEEP_AWAKE: bool = true;\n",
    ),
    (
        UI,
        "const DIAGNOSE: bool = true;\n",
        "const DIAGNOSE: bool = false;\n",
    ),
    (
        UI,
        "        app.take_settings(kept.settings(), named);\n",
        "        app.take_settings(kept.settings(), named);\n"
        "        // With KEEP_AWAKE, the last choice in SCREEN_OFF, which never goes\n"
        "        // dark: the panel stays lit until the pages stop.\n"
        "        if KEEP_AWAKE {\n"
        "            app.state.screen_off = skyward_ui::app::SCREEN_OFF.len() - 1;\n"
        "        }\n",
    ),
    # What this panel's frame is.
    (
        TOML,
        "# （baseline_test / tp_fw_update / coordinate / oplus_tp_direction ...）。\n"
        "writes = []\n",
        "# （baseline_test / tp_fw_update / coordinate / oplus_tp_direction ...）。\n"
        "writes = []\n"
        "# 面板自报竖屏 2120x3000（x 0..21199, y 0..29999），我们扫描输出是横屏\n"
        "# 3000x2120：实测左上角 (20579, 360)、右下角 (279, 29370)，即转 90 度。\n"
        "rotate = 90\n",
    ),
]


def main() -> int:
    texts = {p: p.read_text() for p in {path for path, _, _ in EDITS}}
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
