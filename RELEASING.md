# Release process

Building does not publish sources, create
a GitHub release or post to XDA. The model for eventual publication is
R0rt1z2's separation of device sources, downloadable artifacts and
[device-specific installation threads](https://github.com/R0rt1z2/amonet/tree/mt8163-echo-show).

When preparing a public source release, identify the exact source commit
and pinned manifest, supported device and stock build, build commands,
known limitations and validation results. Link the matching recovery source,
OS source, Firebreak installer and FTVDB stock record. Retain existing
licenses and credits. Record changes against the preceding release.

Four artifacts of this tree are meant for publication, and Firebreak fetches
each as it fetches boot-root.zip: from a fixed URL, pinned by SHA-256 and
size. None of the four holds anything of Amazon's; Firebreak makes what does
itself, the loaders and the rooted system image, from Amazon's own OTA. All
four go into one release, tagged for the recovery it was made with,
`recovery-<build date>`, so one URL serves the set Firebreak's pins name. The
sections below have each: the recovery, the ADB daemon, the policy tool and
the UBI helper. All four of the release of 2026-11-30 ran on one Echo Dot
(5th Generation) on 2026-12-01; the recovery of 2026-12-20, which carries
the light ring's script, ran on one Dot on 2026-12-21, in Firebreak's
unlock from end to end.

## The recovery to publish

`cannoli_twrp.prebuilt` makes it (README.md, "Publish the recovery"): the
recovery ramdisk and the headless graphics library with a manifest. Neither
is Amazon's. `boot_b.img` keeps Amazon's kernel and device tree, so it is not
published: Firebreak packs it at install time, and a maintainer's own build of
it stays a local build output.

1. Build, and check that the result packs: `cannoli_twrp.pack` into a
   directory under `work/`.
2. Run it on a Dot before the first release of a new recovery, or say in the
   release notes that nobody has. The archive of 2026-12-20 ran on one
   Dot on 2026-12-21, in Firebreak's unlock from end to end, its ring filled
   in TWRP's orange.
3. `python3 -m cannoli_twrp.prebuilt --ramdisk ... --graphics ... --output
   work/prebuilt`. It prints the archive's name, size and SHA-256. The same
   inputs give the same archive, so the numbers can be reproduced.
4. Create a GitHub release on this repository tagged
   `recovery-<build date>`, as in `recovery-2026-11-30`, and attach the
   archive and `SHA256SUMS`, and with them the other three artifacts, the
   daemon, the policy tool and the UBI helper, each with its `SHA256SUMS`:
   one release holds all that Firebreak downloads. The date is the one in the
   archive's name. Name the source in the release notes, as "Notices and
   source" below says.
5. Put the archive's name, size and SHA-256, and the release URL, in
   Firebreak's Cannoli route. A published archive is never replaced under
   the same name: a new build gets a new release and new pins.

Publish only artifacts intentionally built for distribution. The ramdisk
names `firebreak` on `buildhost` as its builder, which `build.sh` fixes for
the make; read `ro.build.user` and `ro.build.host` over before uploading all
the same, as the last check that the build was the script's.

## The ADB daemon to publish

Rooted Fire OS needs a daemon that runs as root and asks for no key, which
the stock user build does not have. Bundles of the old route took Google's
daemon out of his Android 7.1.1 emulator image. That is AOSP `system/core/adb`:
built here from the public tag, it differs from Google's in 32 bytes, the
build ID and the commit hash in its version string. Google's SDK terms let a
component under an open-source licence be passed on under that licence. But a
static Android 7.1.1 daemon links `external/fec`, Phil Karn's Reed-Solomon
code under the LGPL, through its verity services; of Google's build we could
offer neither the objects to relink against a changed library nor its exact
sources. So the daemon to publish is built here, without the remount and
verity services and so without that library: `adbd/build.sh`, then
`python3 -m cannoli_twrp.adbd_prebuilt` (README.md, "Publish the ADB daemon").
It is AOSP code under Apache-2.0 and BSD-style licences, with GCC's runtime
library under its exception; the archive's `NOTICE.txt` holds the notice file
of every project linked in.

1. Build and pack. The same sources give the same bytes: the daemon
   `8c38b2eb…`, 679,524 bytes, and `adbd-8c38b2eb.zip`, 423,866 bytes,
   `d1cf42b1…`, from three builds. The archive's notice names
   cannoli-os-builder, whose script built the daemon; that script is this
   repository's `adbd/build.sh` now, unchanged, and a rebuild here packs the
   same archive.
2. Run it on a Dot before the first release of a new daemon, or say in the
   release notes that nobody has. This one gave a Dot root adb over USB with
   no key on 2026-12-01.
3. Attach the archive and its `SHA256SUMS` to the recovery's release,
   `recovery-<build date>`, which holds all that Firebreak downloads.
4. Put the archive's name, size and SHA-256, and the release URL, in
   Firebreak's Cannoli route. It is never replaced under the same name: other
   bytes get another name, release and pins.

This is the maintainers' reading of those licences and terms, not legal advice.

## The policy tool to publish

Firebreak makes the Echo's rooted system image on the computer, and the one
program the Echo runs for that in recovery is `magiskpolicy`, which TWRP
lacks: topjohnwu's, unmodified from his Magisk v30.7, in one archive made by
`python3 -m cannoli_twrp.tools_prebuilt` (README.md, "The policy tool to
publish"). It is under the GPL, version 3; `NOTICE.txt` in the archive carries
the licence's full text and where Magisk's source is. A release of the binary
has to offer its corresponding source from the same place.

1. Pack. The same APK gives the same bytes: `magiskpolicy` `e5fafc1f…`,
   256,104 bytes; `cannoli-tools-0ff82b74.zip`, 163,912 bytes, `7a637662…`,
   the same from two packings.
2. Attach the archive and its `SHA256SUMS` to the recovery's release,
   `recovery-<build date>`, which holds all that Firebreak downloads.
3. Name the Magisk tag, `v30.7`, in the release notes, with its repository.
4. Put the archive's name, size and SHA-256, and the release URL, in
   Firebreak's Cannoli route. It is never replaced under the same name: other
   bytes get another name, release and pins.

The same reading of that licence applies as above, and the same reservation:
this is not legal advice.

## The UBI helper to publish

`ubivol.img` is `ubivol/ubivol.c`, this repository's own BSD-2-Clause code,
compiled by `ubivol/build.sh` with NDK r21e and stripped: a static ARM32
executable with nothing of Amazon's in it. The same source and the same NDK
give the same bytes: `8b9aa06a…1eff`, 406,036 bytes, from the 2026-11-20
bundle, from a rebuild on 2026-11-30, and from this tree on 2026-12-01.

1. Build it, or take it from a build that gave the same hash.
2. Attach the file and a `SHA256SUMS` to the recovery's release,
   `recovery-<build date>`, which holds all that Firebreak downloads.
3. Put its name, size and SHA-256, and the release URL, in Firebreak's
   Cannoli route. A file is never replaced under the same name: changed
   source gives another hash, so another release and other pins.

## Notices and source

The ramdisk is this tree's own build, and it carries more than TWRP's
Apache-2.0 code: `sbin/bash` and `sbin/nano` (GPL-3.0), the e2fsprogs tools
(GPL-2.0), `sbin/toybox` (BSD), and `sbin/adbd`, which statically links the
LGPL Reed-Solomon library of Android 9's `external/fec` through its verity
code. For all of these the corresponding source is the same thing: this
repository at the release's tag, whose `manifests/pinned.xml` and `patches/`
build that very ramdisk. Say so in the release notes: name the tag and this
repository as the source, and that each project stands at the revision the
manifest pins.

The daemon, the policy tool and the UBI helper were built and first packed
by cannoli-os-builder, which also assembled the bundles of Firebreak's earlier
route. Firebreak makes the rooted system image itself now and needs no bundle,
so that repository is retired: the three moved here on 2026-12-01 with their
scripts, and their releases are this repository's.

An eventual XDA opening post should identify Cannoli/NS6575/8349, point to
those exact sources and downloads, and link the installation and restore
guide. Include what works, untested operations, changes and credits. The
Firebreak guide has the install and its return to stock. Link the real thread
from the supported-device table once one is published; until then the
Firebreak guide is the installation entry.

The recoveries of 2026-11-30 and 2026-12-20 are published as
`recovery-2026-11-30` and `recovery-2026-12-20`, each with
the other three artifacts. No XDA thread is claimed.
