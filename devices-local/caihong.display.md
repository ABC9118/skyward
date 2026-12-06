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

## The gate off, and then the mode

A build with `DISPLAY_NICETIES = false` (`21f10a9`) behaves exactly like
`807eeb2`: what reaches the panel is not the pages, it looks like noise, adb
answers for a few seconds, then the watchdog resets the SoC into EDL. So the
three things the gate turned off are not what kills it. Drawing a frame is.

The fastest refresh is the most demanding thing to set up. Here it is 144 Hz
through the display processor's own compression, split over two mixers, and
`KmsSurface::open` is written from the 13 Ultra's arrangement of exactly that.
At 60 Hz the panel is in the mode the boot splash already runs in.

So `crates/skyward-ui/src/surface.rs` now takes the refresh nearest 60 Hz at
the preferred size, and keeps that one mode throughout instead of coming up in
the panel's preferred mode and switching to another. A build with that change
(`e6572c8`) dies the same way, at 60 Hz as at 144 Hz.

## What the panel and the system say, without the driver in the way

The modes are `3000x2120x120vid` and six more, all the same size, `vid` being a
video-mode panel: the DSI stream runs continuously and the panel is not told
when to take a frame. `dumpsys display` calls the screen 2120x3000 because the
install rotation turns it; in the kernel it is 3000 by 2120. Six `sde-crtc`s
and one plane set drive it.

`/vendor/etc/displayconfig/*.xml` is brightness maps only. The topology and the
compression are not in it; they are in the connector's `mode_properties` blob,
which only the driver hands out.

Two things follow. The noise on the panel is `bufs[0]`, a dumb buffer that was
mmapped and never written — the display processor accepted the arrangement well
enough to scan it out. And `38dbe3f`, which ran the whole of
`KmsSurface::open` and then stopped at the backlight, cycled through that same
commit for as long as it was watched without the kernel stopping. So setting
the mode is not what kills this phone. What comes after it is: most likely the
first page flip waiting on a frame the display processor never reports done,
possibly a block device call in the rest of the setup.

Neither can be told apart by guessing. `DIAGNOSE_PARK_SECS` in
`crates/skyward/src/main.rs` makes the recovery describe the panel into
`/skyward/run/kms.txt`, then hold still for three minutes before the pages come
up. During that stillness the shell is root on a live kernel: the description
can be read, `dmesg` taken whole, and `dmesg -w` left running on the host, which
keeps the moment the kernel stops even though the reset clears pstore — this
phone's `/sys/fs/pstore` is empty.

`kms::report` is a function of the module beside `KmsSurface`, not a method on
it: it opens the card itself, and the recovery calls it there, before the
pages, so the description exists even on a start that never shows anything.

Set `DIAGNOSE_PARK_SECS` back to zero once the arrangement matches the panel.
