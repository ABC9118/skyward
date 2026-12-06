# The display gate, and what it is for

The OnePlus Pad Pro's CSOT NT36532 gives none of the properties `NORMAL_MAX`
lists, so `normal_max()` failed, `Backlight::open()` passed it on, and the pages
ended before the first frame — the panel lit by the bootloader alone and init
starting the service again, forever. That is fixed: the slider falls back to
the backlight's own `max_brightness`, 2047 here, which the panel's device tree
gives as `qcom,mdss-dsi-bl-max-level` as well.

Past that fix the phone dies. adb comes up and, one to two seconds later, the
kernel stops answering; the watchdog resets the SoC about ten seconds after
that and XBL lands in EDL (`05c6:900e QUSB_BULK`).

`DISPLAY_NICETIES` in `crates/skyward/src/ui.rs` turns off the only three
things the pages do besides drawing a frame: the three extra canvases kept for
a slide, the switch to the panel's fastest refresh rate, and every write to the
backlight's `brightness`. A build with it off (`21f10a9`) dies the same way at
144 Hz, and `e6572c8` dies the same way at 60 Hz, so none of the three and no
refresh rate is the cause.

## What it is built on

`stock-base` carries the 2026-12-06 ColorOS 17 stock recovery, `40ebbb55`, as
`recovery.img`: one asset, 104857600 bytes, no `skyward/` tree inside.

## What the panel says about itself

`kms::report` — a function of the `kms` module, not a method on `KmsSurface` —
prints the connector's `mode_properties` blob, and `detect-admin` reads it
without the pages coming up. This panel's seven modes are all one mode:

```
mode_name=3000x2120x120vid | bit_clk_rate=1254876800 | submode_idx=0
  | bpp_mode=1 | dsc_mode=1 | topology=sde_quadpipe_dscmerge
```

and the same six keys repeat for 144, 90, 60, 50, 48 and 30 Hz, differing only
in `submode_idx`. So: four layer mixers merged, the display processor's own
compression on, one bit clock for all of them. `capabilities` names it
"Dual dsi csot nt36532 video mode panel with DSC", `bit_depth=16`, backlight
2047. `SdeMode::find` reads `quadpipe` as four mixers and `dsc_mode=1` as
compressed, and puts one primary plane over each quarter of the screen — which
is what the driver's own four primary planes on CRTC 205 are for.

The CRTC was already `ACTIVE=1` in the 120 Hz mode when the pages were still
holding: the bootloader had set the pipeline up and left it scanning. Whatever
the pages do, they do on top of that.

## Where the phone ends

A still of three minutes with the panel described first (`230cbbe`) put the
whole start in the kernel log. The commit that lights the panel happens at
195.113 s, the backlight going 1023 to 200, and in the same commit worker, on
the touch driver's panel notification:

```
[TP0]touchpanel: tp_resume: do not resume twice.
Unbalanced enable for IRQ 246
WARNING: CPU: 2 PID: 522 at kernel/irq/manage.c:783 enable_irq+0x98/0xf4
 enable_irq
 ts_panel_notifier_callback [oplus_bsp_tp_common]
 panel_event_notification_trigger [panel_event_notifier]
 _sde_kms_drm_check_dpms [msm_drm]
 sde_kms_complete_commit [msm_drm]
 _msm_drm_commit_work_cb [msm_drm]
```

The commit is not always fatal: `38dbe3f` went through the same commit every
four seconds, in the loop of a start that stopped at the backlight, without the
kernel stopping. Nor is the warning the last word — the log goes on for another
27 ms.

The pages' own setup finishes: mounting `super`, `persist` and `metadata`,
starting the recovery's services, the backlight's fallback, the settings, and
the WLAN worker that finds no vendor libraries. The last line is that worker at
195.166 s, and the kernel log stops four milliseconds later, with
`kernel.panic_on_rcu_stall=1` on the command line and an empty
`/sys/fs/pstore`. So the phone stops at the first frame drawn, and the frame
before it is the one thing left untested.

## The hold

`DIAGNOSE` in `crates/skyward/src/ui.rs` makes the pages, in their first turn,
wait before `show` until `/skyward/run/go` exists, and say so:

```
diag: the pages hold for /skyward/run/go
diag: the gate is open          (after: adb shell touch /skyward/run/go)
diag: the first frame is on its way
```

That leaves the shell root on a live kernel with everything else already done,
no clock to beat, and `dmesg -w` on the host to keep the moment — which the
reset cannot take away, as pstore is empty. If the third line never comes, the
frame is what ends the phone; if it comes and the phone still stops, the frame
reached the display processor and what follows it does not.

## What the gate said

With the gate (`0bd803e`) the third line did come, and 450 µs after it:

```
 8.746002 diag: the pages hold for /skyward/run/go
38.652296 diag: the gate is open
38.723314 diag: the first frame is on its way
38.723764 Unexpected kernel BRK exception at EL1
          Internal error: BRK handler: 00000000f2005512 [#1] PREEMPT SMP
          CPU: 4 PID: 559 Comm: crtc_commit:205
          pc : _sde_crtc_blend_setup+0x1570/0x15dc [msm_drm]
```

`present()` returned before the kernel stopped, so the frame was handed over
whole. What ends the phone is the commit worker running the second commit — the
one that differs from the first by four framebuffer ids and a page flip event —
and inside it the display processor's blend setup calls `BUG()`. The first
commit, at 8.7 s, went through the same worker, lit the panel, raised the same
harmless touch warning and stopped nothing. So the modeset, the backlight, the
mounting and the touch are not the cause: the first page flip is.

## Writing where the display reads

`PLAIN_SCANOUT` in `crates/skyward-ui/src/surface.rs`, true for now, keeps the
frames out of the kernel's hands: every frame is drawn into the buffer the first
commit bound (`back` pinned to zero) and `present()` returns without filling a
request or committing anything. The pipeline the bootloader left active scans
that buffer for as long as the phone runs, so pixels appear as they are written
— one buffer, no flip, and tearing where a frame is written while it is read.

That is a way to see the pages, not a way to drive a panel. The proper flip is
still unsolved: the second commit differs from the first by four framebuffer
ids, and it is that commit which calls `BUG()` in the blend setup. Sending the
whole plane state with every flip, or driving the panel through DSC with a
single plane, are the two directions left, and either wants the source this
kernel was built from.

`DIAGNOSE`, `DIAGNOSE_GATE`, `DISPLAY_NICETIES` and `PLAIN_SCANOUT` go once the
panel is understood.
