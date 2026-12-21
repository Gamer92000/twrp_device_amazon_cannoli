# Validation

Validated on x86-64 Linux on 2026-11-13 during extraction from Firebreak PR #1.

- The OS preparer downloaded the 8349 OTA through the live FTVDB record and
  verified its SHA-256, all extracted stock images, NDK, Magisk policy tool
  and emulator ADB daemon. This used a new input directory.
- The TWRP preparer independently extracted and verified the boot image from
  a local copy of that pinned OTA.
- `build.sh` verified all 226 source-project HEADs against the pinned manifest
  and compiled the recovery ramdisk and headless graphics library into a
  fresh `OUT_DIR`. It reused the existing synced source checkout and cached
  Python 2.7 toolchain; a new network sync was not exercised.
- Recovery packaging produced `boot_b.img` and its serial/hash manifest.
  The OS builder accepted that artifact and built the full nine-image bundle
  with a synthetic validation serial, using the documented root build command.
- Firebreak's actual `load_bundle` accepted the finished format-1 bundle.
- Recovery and all five loader images matched the original builder byte for
  byte when given the same freshly compiled inputs and serial. The OS patch
  implementation is AST-identical to the PR head apart from import paths.
- Python 3.10 tests passed: 52 in the OS builder and 46 in the TWRP builder.
  Ruff checks/formatting and TWRP shell syntax checks passed.
- Firebreak's Linux Python 3.9.25 suite passed 1,372 tests, with four platform
  skips and the Apple-specific floor test deselected. All 57 covered runtime
  modules exceeded 90% line coverage (minimum 92.59%). Lint and package builds
  passed. The exact Apple Python 3.9.6 check belongs to Firebreak's macOS CI.

This validates the repository split and artifact handoff. No device was
flashed during this extraction. Prior hardware validation belongs to the
original Firebreak PR; this does not extend that hardware coverage or certify
generic TWRP operations on Cannoli NAND.

## R0rt1z2 layout follow-up

The recovery device tree was moved to the repository root to follow
R0rt1z2's Echo trees. All six device configuration files remain byte-identical
to the preceding commit and to the files staged by the revised build wrapper.
The wrapper completed an incremental recovery build from the same pinned
sources, packaging passed, and the OS builder accepted the resulting recovery
manifest and image. Recovery tests (46), lint and shell syntax passed.
Firebreak's documentation lint passed after updating the repository links.
No device was flashed for this layout change.

## Re-runnable build follow-up

2026-11-30: `build.sh` takes the manifest from this checkout instead of a
throwaway manifest repository, keeps `repo init` off the terminal, syncs on
every run, and points the prebuilt GCC 4.9 drivers' and assembler's shebangs
at the locally built Python. On Ubuntu 26.04, on a terminal, from an account
with no git identity and an empty `work/`, the script had died in `repo init`
asking for a git identity; with only that fixed, the build stopped at 12% and
83% on those shebangs. With all of it, that run synced all 226 pinned projects
over the network, built Python 2.7.18, compiled the recovery and passed
packaging. The first sync at `JOBS=$(nproc)` on 32 threads was twice stopped
by HTTP 429 from android.googlesource.com and resumed by a second run. On
Arch, `repo init` from the checkout was exercised without a git identity; the
rest of the script is what passed there before. Recovery tests (46), lint and
shell syntax passed. No device was flashed for this.

## Recovery serial follow-up

2026-11-30: the recovery's USB gadget takes its serial from `ro.serialno`
where packaging used to substitute one, `cannoli_twrp.pack` takes no
`--serial`, and `recovery.json` carries none, so one build serves every Dot.
Packaging tests (42) and lint pass. No image was rebuilt and no device was
flashed for this: that the recovery's `ro.serialno` holds the Dot's own
serial still has to be confirmed on hardware.

## Prebuilt recovery follow-up

2026-11-30: `build.sh` ran end to end on Arch from an empty `work/`: Google's
launcher (2.71) on the path, `JOBS=12`, 32 cores. It synced all 226 pinned
projects, built Python 2.7.18, and compiled the recovery in 1 min 43 s. The
headless graphics library is byte-identical to the 2026-11-14 build
(`849cb992…`); the ramdisk (`b9f3b193…`, 11,640,528 bytes) differs from that
one only in what the build stamps into it: the date, and the account and
machine it was built on (`ro.build.user`, `ro.build.host`, the fingerprints,
and the same string in `sbin/adbd`). `file_contexts.bin` differs too, in
5,868 of its 674,825 bytes, from one build to the next with the same
sources; why was not looked into.

`cannoli_twrp.pack` packed that build into a recovery of 13,258,752 bytes
(`b937fbb0…`), with no serial given. The packer Firebreak carries now
(`firebreak/cannoli_build.py`) made the same image from the same inputs,
byte for byte, and made every image of the 2026-11-20 bundle byte for byte
from that bundle's own inputs, given the USB gadget asset it was packed
with then. The archive to publish is `twrp-cannoli-3.7.0_9-0-2026-11-30.zip`,
11,723,559 bytes, `124f8820…579c`, the same from a second run. Recovery
tests (51), lint and shell syntax pass. No device was flashed: this recovery
has not run on a Dot, and neither has one that reports `ro.serialno`.

## Fixed builder names, and a rerun after a new commit

2026-11-30: the build above stamped the account and the machine it ran on
into the ramdisk (`ro.build.user`, `ro.build.host` and the fingerprints).
`build.sh` now tells the make a fixed pair, `firebreak` on `buildhost`,
with `BUILD_USER` and `BUILD_HOST` to set others. Upstream's published
recovery, which Firebreak fetches, names its own builder (`bboe` on
`github`); this tree does not. A clean rebuild (1 min 49 s) has neither
name anywhere in its ramdisk, and differs from the first build in the six
files the identity reaches: both property files, `sbin/adbd`,
`sbin/libminadbd.so`, `file_contexts.bin` and `ramdisk-files.sha256sum`.
An incremental rebuild does not restamp, since the build sees nothing
changed: the names are only changed by building without `out/`. The
`ro.build.version.incremental` string keeps six characters of the user, as
the build always does: `eng.firebr.20261130.125820`.

The same day a rerun failed before compiling: after a new commit in this
repository, `repo sync` stopped with `UpdateManifestError`, because the
manifest checkout had been made shallow with the 226 projects and could
not be rebased onto the new commit. `build.sh` now takes that one checkout
whole at once and leaves the projects shallow. On this tree the rerun then
followed the new commit and rebuilt in 14 s.

The archive to publish is made from the clean rebuild:
`twrp-cannoli-3.7.0_9-0-2026-11-30.zip`, 11,723,898 bytes, `41316623…d55f`,
with the ramdisk `cb0d0e85…` (11,640,525 bytes) and the graphics library as
before. It replaces the one named above, which was not published. The
recovery it packs to is 13,254,656 bytes (`b105cdd5…`), and Firebreak's
packer made the same image from the same inputs. Recovery tests (51), lint
and shell syntax pass. No device was flashed.

## Theme version follow-up

2026-11-30: a rerun in place gave a ramdisk whose `twres/ui.xml` and
`twres/splash.xml` still held TWRP's `{themeversion}` placeholder, where the
clean build has `5`; the recovery reads that as theme version 0. TWRP
installs its theme on every make in place and replaces the placeholder in
the install step of its recovery module, which only runs when that module
changes. The archive staged for release was built clean and is not affected.
`build.sh` now removes the installed module when it finds the placeholder, so
that step runs again, and refuses to finish if it is still there;
`cannoli_twrp.pack` and `cannoli_twrp.prebuilt` refuse such a ramdisk. Run
on the tree in that state, the script gave a ramdisk that packs to the
staged archive byte for byte (`41316623…d55f`). Recovery tests (53), lint
and shell syntax pass. No device was flashed.

The archive's ramdisk is this tree's own build and carries GPL and LGPL code
besides TWRP's; RELEASING.md now says what, and that the release's tag is
the corresponding source.

## The daemon, the policy tool and the UBI helper moved here

2026-12-01: Firebreak makes the rooted system image on the computer now and
needs no bundle, so cannoli-os-builder, which assembled them, is retired and
its three publishable artifacts moved here with their scripts.

- `ubivol/build.sh`, with the NDK r21e of echo-dot-assist's `toolchain/`, gives
  `ubivol.img` `8b9aa06a…1eff`, 406,036 bytes: the staged file's bytes, the
  fourth build to do so.
- `cannoli_twrp.tools_prebuilt` packs `cannoli-tools-0ff82b74.zip`, 163,912
  bytes, `7a637662…`, the staged archive's bytes. Its `--fetch` is new here: the
  APK download cannoli-os-builder's preparer did, on its own.
- `adbd-8c38b2eb.zip` `d1cf42b1…` is the archive cannoli-os-builder packed
  from the tree its `adbd/build.sh` built, three times alike; it was not built
  again here. The script, the manifest, the patch and the packer are unchanged,
  and the packer's notice still names that repository, so a rebuild here packs
  the same archive.

Recovery tests (69), lint and shell syntax pass. No device was flashed.

## The light ring

2026-12-20: the recovery took nothing over from the kernel on a Dot's ring,
which turned for as long as TWRP ran, the kernel's own `boot-anim` animation.
The ramdisk carries a script for it now, as Laser's does. It was written
from the stock images this tree builds over, from Laser's tree and from the
tester's account of the one Cheesecake, and run on a computer. **The script
ran on one Dot on 2026-12-21**, in the build below, and filled its ring in
TWRP's orange: "The build of 2026-12-20 on a Dot" says what was read.

- **The ring in the device tree.** Each of the five device trees in the
  stock boot image lists three controllers for the ring under
  `/soc/i2c@10019100/`: `lp5036@31`, `is31fl3246@31` and `aw21036@36`, each
  `disabled`, each with twelve LEDs under it, labelled `ledmod_0` to
  `ledmod_11`, with `boot-anim` as the trigger of each. Each lists nine for a
  clock display too, the same three kinds at `0x30`, `0x32` and `0x33` and
  at `0x34`, `0x35` and `0x37`, with one LED labelled `frame_0`, `frame_1`
  or `frame_2` under each. The stock U-Boot names all twelve paths by its
  strings, with `led_rgb_lp5036`, `led_rgb_is31fl3246`, `led_rgb_aw21036`,
  `led_dt_prop` and `enable_correct_hardware_config_in_dt`, and is taken to
  enable the board's own in the tree before it starts the kernel, by a
  bitfield. Which controller a Dot carries was read on none until the run of
  2026-12-21, whose kernel names an LP5036.
- **The kernel's names, as read on Brownie, Laser and a Dot.** The kernel is
  taken to name an LED for its label after its controller's name, or by the
  label alone: on Brownie, Laser and the Dot of 2026-12-21, read over adb,
  they are `lp5036:ledmod_0` to `lp5036:ledmod_11`, and the tester of the one
  Cheesecake read its ring as a TI LP5036. So
  `recovery/root/sbin/cannoli-leds.sh`, which the build
  copies into the ramdisk as `/sbin/cannoli-leds.sh`, is Brownie's script
  with the controller found at run time: every controller that names an LED
  `ledmod_0` is taken for the ring's, LP5036 first and the rest in name
  order, and where there is none the script writes nothing, says in its
  log, `cannoli-leds.log`, what the kernel does name, the once, and stays,
  as its looks do, since init starts a service again that ends, and a
  script that ended would be started, and say it, again without end. A
  display's LEDs are labelled otherwise, so none of its controllers is
  taken. `tests/test_leds.py` runs the script, under this computer's `sh`,
  which is bash and not recovery's mksh, on a ring of files under each of
  the three names, by the label alone, beside a display's, with fewer than
  twelve LEDs, and with none.
- **The init file.** `recovery/root/init.recovery.mt8519.rc` held stock's
  `setprop sys.usb.ffs.aio_compat 1` and its write to `mt_usb`'s `cmode`,
  and both packers emptied it. It names the script a service and starts it
  once adbd is ready, on `sys.usb.ffs.ready=1`, and `cannoli_twrp.pack`
  leaves it as built, and with `cannoli_twrp.prebuilt` refuses a ramdisk
  whose init file does not start the script or whose script is no shell
  script. Init imports the file as the recovery's own,
  `/init.recovery.${ro.hardware}.rc`: the stock U-Boot's string for the
  kernel's command line names `mt8519` in `androidboot.hardware`, as
  Laser's names `mt8512`, where the run of 2026-12-17 showed that import
  starting the script. The run of 2026-12-21 showed it on a Dot, where
  `ro.hardware` read `mt8519`. Stock's two lines are left out, as they were
  from every recovery that has run, and `usb.rc` sets the property itself.
- **Firebreak's pins name this build**, `recovery-2026-12-20`, and for it its
  packer leaves the init file alone, as it does Laser's. Until this build it
  pinned the archive of 2026-11-30 and emptied the file, so the recovery it
  made kept its ring turning. The run below took the archive from a
  computer's cache, checked against the hash below, before the release
  existed.
- **The build of 2026-12-20.** `build.sh` ran on x86-64 Arch from a fresh
  output directory, `OUT_DIR` under `work/`, over the stock `boot.img` of
  the 8349 OTA as Firebreak's cache holds it, which hashes to
  `images.STOCK`, with all 226 pinned revisions checked: 3 min 26 s of make
  with 6 jobs, in one run. A build of that day's first script, made in place
  a second time, put TWRP's `{themeversion}` back, as "Theme version
  follow-up" says a make in place can, and the script stopped on it, as it
  is written to; nothing of it was kept. `ramdisk-recovery.img` is
  11,646,276 bytes gzipped, 28,416,582 uncompressed, 3437 entries, and
  names `firebreak` on `buildhost`; `sbin/cannoli-leds.sh` is in it as an
  executable and `init.recovery.mt8519.rc` with it, both with the tree's
  bytes. `libminuitwrp.so` is the headless build, 248,744 bytes.
- **Against the ramdisk of 2026-11-30**, the one Firebreak pinned until this
  build, one entry is added and none is gone, the script, 5759 bytes;
  `init.recovery.mt8519.rc` is 876 bytes for 92; `prop.default` and
  `sbin/adbd` differ in their build stamps; `file_contexts` in its three
  `#line` paths, the output directory's; `file_contexts.bin` and the two
  file lists differ too; and 98 ELF entries differ, 95 of them in their
  build id and their compressed debug data alone, their code and data the
  same bytes, `sbin/libminadbd.so` in `.rodata` as well, and `init` in its
  code and data, which was not traced further.
- **`cannoli_twrp.pack`** passes on it and, over the stock `boot.img`,
  gives `boot_b.img`, 13,258,752 bytes, 417,792 under the 13,662,208 a boot
  volume holds, where the build of 2026-11-30 gave 13,254,656. The fifteen
  signed streams are stock's, and the script and the init file are as
  built. `cannoli_twrp.prebuilt` gives
  `twrp-cannoli-3.7.0_9-0-2026-12-20.zip`, 11,730,411 bytes,
  `a47d6057…89c37`, the same from a second run.

Recovery tests (87), lint and shell syntax pass. The build has run on one
Dot, below, and on no other Echo.

## The build of 2026-12-20 on a Dot (2026-12-21)

Firebreak's `unlock --device cannoli` ran on one Echo Dot (5th Generation)
with the archive above, which Firebreak's pins name and which it took from a
computer's cache, checked against its hash, before the release existed. Its
packer left the init file alone and made `boot_b.img`, 13,258,752 bytes, as
`cannoli_twrp.pack` does. Firebreak wrote it to slot B, and the Dot
restarted into TWRP. What follows was read over adb in that TWRP, and the
ring's colour by eye. No serial is recorded.

- **The ring filled in TWRP's orange and stayed lit**, by the account of the
  one who ran it.
- **The kernel names the ring's LEDs as it does on Brownie and Laser.**
  `/sys/class/leds` holds `lp5036:ledmod_0` to `lp5036:ledmod_11` and
  nothing else: the ring is behind an LP5036 on this Dot, and no LED of a
  clock display is named.
- **Init imported the init file and started the service.** `ro.hardware`
  read `mt8519`, and the kernel's log has
  `init: starting service 'cannoli-leds'...` 10.5 s after the kernel began,
  and no line saying the service ended. `ps` shows it, pid 173:
  `sh /sbin/cannoli-leds.sh`.
- **The script had nothing to say.** `cat /tmp/cannoli-leds.log` printed
  nothing.
- **What the script wrote read back nearly as written.** Each of the twelve
  LEDs read `255` for `brightness` and `252 115 0` for `red`, `green` and
  `blue`, where the script wrote 255, 255, 127 and 0. On Brownie they read
  back as written. What scales the two on a Dot is not traced.
- **The run went on from end to end.** Firebreak's cache and its backup
  folder on the computer show it: the archive unpacked at 01:11, `boot_b.img`
  made at 01:13, slot A, slot B and `misc` backed up from 01:22, and the
  rooted system image, 120,606,720 bytes, built at 01:23, after the policy
  was patched in TWRP. The image went to slot A, and the Dot came up in
  rooted Fire OS, by the account of the one who ran it. No layer was given,
  so the image is plain rooted stock.
- **The Dot ran the recovery a second time that day**, when `unlock` ran
  again on it from rooted Fire OS, with a layer: taken into TWRP through the
  loader, and from end to end as well, by the account of the one who ran it.
