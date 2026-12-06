# The display gate, and what it is for

The OnePlus Pad Pro's CSOT NT36532 gives none of the properties `NORMAL_MAX`
lists, so `normal_max()` failed, `Backlight::open()` passed it on, and the pages
ended before the first frame — the panel lit by the bootloader alone and init
starting the service again, forever. That is fixed: the slider falls back to
the backlight's own `max_brightness`, 2047 here, which the panel's device tree
gives as `qcom,mdss-dsi-bl-max-level` as well.

Past that fix the phone dies. adb comes up and, one to two seconds later, the
kernel stops answering; the watchdog resets the SoC about ten seconds after
that and XBL lands in EDL (`05c6:900e QUSB_BULK`). Four runs, four times the
same shape; the adb session lasts 11.1, 11.7, 11.8 and 11.8 seconds.

`DISPLAY_NICETIES` in `crates/skyward/src/ui.rs` turns off the only three
things the pages do besides drawing a frame:

- the three extra canvases kept ready for a slide — 76 MiB of display memory
  at 3000x2120
- the switch to the panel's fastest refresh rate
- every write to the backlight's `brightness`

A build with it off answers one question: is the hang in one of those three, or
in drawing a frame itself. The panel stays at the level the bootloader left,
200 of 2047, so the screen is dim but should still show the pages.

If that build stays up, put the three back one at a time. If it dies the same
way, the display path is not the place to look next and the recovery is better
used with the pages on another route.

## What it is built on

`stock-base` carries the 2026-12-06 ColorOS 17 stock recovery, `40ebbb55`, as
`recovery.img`: one asset, 104857600 bytes, no `skyward/` tree inside. A
Skyward build sat on that tag for a day; it is gone, and the packer never takes
a product as a base again.
