# TWRP device tree for Amazon Cannoli

Build headless TWRP and package a slot B recovery FIT for the Echo Dot
(5th Generation), codename **Cannoli**, on stock **NS6575/8349**.
This is an unofficial recovery builder. It never connects
to or flashes a device and does not depend on Firebreak. Besides the recovery,
it builds and packs the three other files Firebreak downloads for this Echo:
the adb daemon, the SELinux policy tool and the UBI helper.

## Supported device

| Device | Codename | Stock build | Installation |
| --- | --- | --- | --- |
| Echo Dot (5th Generation) | cannoli | NS6575/8349 | [Firebreak guide][install] |

The root device-tree layout follows
[R0rt1z2's Echo recovery trees][example]. `AndroidProducts.mk`,
`BoardConfig.mk`, `omni_cannoli.mk`, `vendorsetup.sh` and `recovery/`
map directly to `device/amazon/cannoli` in an Android source checkout.
Our pinned manifest and packaging helpers live alongside that tree.

## Build on x86-64 Linux

Use Python 3.10 or later and a dedicated TWRP tree. Allow about 26 GB.
Run these commands from this repository root:

```sh
sudo apt install python3 git repo build-essential unzip curl rsync bc bison \
  flex libssl-dev libxml2-utils xsltproc zlib1g-dev gcc-multilib g++-multilib lib32z1
python3 -m cannoli_twrp.prepare "$PWD/work/inputs"
export STOCK_IMAGES="$PWD/work/inputs/images"
export TWRP_TREE="$PWD/work/twrp"
bash build.sh
```

The preparer resolves [FTVDB's Cannoli 8349 record][firmware], verifies the
pinned OTA SHA-256 and extracts/verifies the stock boot FIT. To use a local
OTA, add `--ota /absolute/path/to/update.bin`. There is no hardcoded CDN
fallback.

`build.sh` syncs `manifests/pinned.xml` and checks all 226 project revisions
before building. It stages the root device-tree files at `device/amazon/cannoli`,
extracts the stock kernel, and applies the headless graphics and host build
patches. A hash-pinned Python 2.7.18 is built locally for legacy Android build
tools; the Python modules in this repository use Python 3. `JOBS` defaults
to 4. Android's `OUT_DIR` can select a fresh output directory.

Run `build.sh` again after a sync stops partway: it resumes where it stopped.
The build needs no git identity and changes no git configuration. It runs
again after this repository gains a commit as well: the 226 projects stay
shallow, and the manifest checkout follows the new commit.

On WSL, keep `TWRP_TREE` on the Linux ext4 filesystem (`~/twrp-cannoli`),
not on the Windows drive: the 9p bridge onto a case-insensitive NTFS target
hangs the source sync around the 20 GB mark. One Ubuntu 22.04 reporter also
needed the `en_US.UTF-8` locale generated first
(`sudo locale-gen en_US.UTF-8`); if a clean build fails on a locale error,
this is the cause.

Package the build:

```sh
PRODUCT="$TWRP_TREE/out/target/product/cannoli"
python3 -m cannoli_twrp.pack \
  --images "$STOCK_IMAGES" \
  --ramdisk "$PRODUCT/ramdisk-recovery.img" \
  --graphics "$PRODUCT/system/lib/libminuitwrp.so" \
  --output "$PWD/work/recovery"
```

If using `OUT_DIR`, set `PRODUCT` to `$OUT_DIR/target/product/cannoli`.
Use a new output directory. The result is `boot_b.img` plus `recovery.json`,
which records the build, image hash/size and input artifact hashes. The
recovery takes no serial: its USB gadget reports `ro.serialno`, the serial
of whichever Dot it runs on, so one build serves every unit.
Packaging retains the stock kernel/device tree and checks that each signed
FIT stream is unchanged. It requires the headless graphics library and
rejects oversized images.

Nothing is built on top of this recovery: Firebreak makes the recovery
image itself at install time, from the archive below and the stock boot
image, and the loaders and the rooted system image too. What it takes from
here are the four archives the rest of this page packs.

## Publish the recovery

`boot_b.img` keeps Amazon's kernel and device tree, so it is never
published. What Firebreak needs to make that image itself is the recovery
ramdisk and the headless graphics library, and neither is Amazon's:

```sh
python3 -m cannoli_twrp.prebuilt \
  --ramdisk "$PRODUCT/ramdisk-recovery.img" \
  --graphics "$PRODUCT/system/lib/libminuitwrp.so" \
  --output "$PWD/work/prebuilt"
```

Use a new output directory. It writes `twrp-cannoli-<version>-<date>.zip`
with those two files and a `recovery.json` that names the TWRP version, the
build date and each file's size and SHA-256, and `SHA256SUMS` beside it. The
same inputs give the same archive byte for byte. It prints the name, size
and SHA-256 to pin in Firebreak, which packs the recovery from it and the
stock boot image at install time. [RELEASING.md](RELEASING.md) has the
procedure.

The ramdisk names `firebreak` as its builder and `buildhost` as its host,
in `ro.build.user`, `ro.build.host` and the fingerprints, so a published
recovery says neither whose account nor which machine made it. `BUILD_USER`
and `BUILD_HOST` set others. An incremental build keeps the names it was
first given; to change them, remove `$TWRP_TREE/out` and build again.

## Publish the ADB daemon

Rooted Fire OS needs a daemon that runs as root and asks for no key, which
the stock user build does not have, and the one to publish is not Google's
either: it is AOSP android-7.1.1_r58's `system/core/adb`, built here from 29
commit-pinned projects. `adbd/build.sh` syncs them into a lean tree (near
4 GB; the host needs Google's `repo` launcher, JDK 8 and a 32-bit loader),
applies one patch and builds the static ARM32 executable. The patch leaves
out adb's remount and verity services, which an Echo does not use and which
are what link Android 7.1's LGPL Reed-Solomon library; what remains is AOSP
code under permissive licences (RELEASING.md, "The ADB daemon").

```sh
ADBD_TREE="$PWD/work/adbd" JOBS=8 bash adbd/build.sh
python3 -m cannoli_twrp.adbd_prebuilt \
  --tree "$PWD/work/adbd" \
  --output "$PWD/work/adbd-prebuilt"
```

Use a new output directory. The same sources give the same daemon, so the
archive is named for it, `adbd-<hash>.zip`: the daemon, a `NOTICE.txt` made
from the notice files of everything linked into it, and an `adbd.json`, with
`SHA256SUMS` beside it. It prints the name, size and SHA-256 to pin in
Firebreak.

## The policy tool to publish

Firebreak makes the Echo's rooted system image on the computer, and the one
program the Echo runs for that in recovery is `magiskpolicy`, which patches
the SELinux policy there and which TWRP lacks: topjohnwu's `magiskpolicy`
v30.7, unmodified from his APK. `--fetch` downloads the APK pinned and takes
the tool out of it, and the packer makes the archive:

```sh
python3 -m cannoli_twrp.tools_prebuilt --fetch "$PWD/work/inputs"
python3 -m cannoli_twrp.tools_prebuilt \
  --policy "$PWD/work/inputs/magiskpolicy32" \
  --output "$PWD/work/tools-prebuilt"
```

Use a new output directory. `cannoli-tools-<hash>.zip` holds the program, a
`NOTICE.txt` with its licence and where its source is, and `tools.json`, with
`SHA256SUMS` beside it. The same APK gives the same archive. It is under the
GPL; [RELEASING.md](RELEASING.md) says what a release of it has to carry.

## The UBI helper to publish

Recovery writes and reads back each UBI volume with `ubivol.img`: this
repository's own C source, under the repository's BSD-2-Clause licence and
compiled as a static ARM32 executable with Android NDK r21e and stripped.
Nothing of Amazon's is in it.

```sh
NDK=/path/to/android-ndk-r21e bash ubivol/build.sh
```

It writes `work/ubivol/ubivol.img` and prints its size and SHA-256. The same
source and NDK give the same bytes, so it can be published once.

## Layout and limitations

- Root `*.mk`, `vendorsetup.sh` and `recovery/`: Android device tree.
- `manifests/pinned.xml`: commit-pinned upstream source projects.
- `patches/`: headless recovery and host build compatibility changes.
- `cannoli_twrp/`: stock preparation, FIT/ramdisk packaging and the
  archives to publish.
- `adbd/`: the ADB daemon's pinned manifest, patch, source check and build
  script.
- `ubivol/`: the UBI helper's source and build script.
- `licenses/`: the licence texts of what the archives to publish carry.
- `tests/`: OTA extraction, firmware resolution, packaging, the light ring's
  script and archive checks.

Cannoli has no screen. Recovery provides an unauthenticated root USB ADB
shell using configfs/FunctionFS, as Laser's does, and takes its light ring
over, as Brownie's and Laser's recoveries do. The ramdisk carries that
itself: `recovery/root/sbin/cannoli-leds.sh`, built in as
`/sbin/cannoli-leds.sh`, finds the ring's twelve LEDs under
`/sys/class/leds` by their labels, under whichever of the three controllers
the device tree lists the kernel names them after, turns each one's
`boot-anim` trigger off and fills the ring in TWRP's orange, and
`recovery/root/init.recovery.mt8519.rc`, which init imports as the
recovery's own, starts it once adbd is ready. Neither packer adds a script
for the ring, and Firebreak has none. **The ring's script ran on one Dot on
2026-12-21**, in the build of 2026-12-20: the kernel named the LEDs
`lp5036:ledmod_0` to `lp5036:ledmod_11`, init started the script, and the
ring filled in TWRP's orange ([VALIDATION.md](VALIDATION.md), "The light
ring"). Firebreak pins that build, with its packer leaving that init file
alone as it does Laser's; until it did, the ring kept turning. Generic TWRP
wipe, format, GUI, encryption and ZIP installation are not validated for its
NAND UBI layout. Use the [Firebreak Cannoli route][install] for installation
and restoration.

```sh
uv run --with pytest python -m pytest -q
uvx ruff check .
uvx ruff format --check .
bash -n build.sh adbd/build.sh ubivol/build.sh recovery/root/sbin/cannoli-leds.sh
```

See [repository conventions](CONVENTIONS.md), [release process](RELEASING.md),
[source provenance](NOTICE.md)
and [validation](VALIDATION.md). No firmware, kernel binary, generated image,
private key or synced Android source tree is committed, and no built binary
either: the archives are attached to releases, not kept in Git.

[firmware]: https://ftvdb.com/echo/firmware/com.amazon.cannoli.android.os/0bf96b3cd8fca30fdd12f61208e44d76-13323246980-fire-os-6-5-7-5-ns6575-8349-2026-10-27/
[install]: https://github.com/Gamer92000/firebreak/blob/main/docs/cannoli.md

[example]: https://github.com/R0rt1z2/twrp_device_amazon_cronos/tree/20f00d86d36fc1e80a232c3b3e037755ccc14462
