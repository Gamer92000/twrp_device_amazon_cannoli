import inspect
from pathlib import Path

import pytest

from cannoli_twrp.images import ASSETS, REQUIRED, RING, recovery

ROOT = Path(__file__).resolve().parents[1] / "recovery" / "root"


def test_recovery_refuses_wrong_stock(tmp_path):
    (tmp_path / "boot.img").write_bytes(b"wrong stock firmware")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        recovery(tmp_path, tmp_path / "ramdisk", tmp_path / "graphics", tmp_path)
    assert not (tmp_path / "boot_b.img").exists()


def test_usb_gadget_takes_its_serial_from_the_dot():
    lines = (ASSETS / "usb.rc").read_text().splitlines()
    serial = [line.split()[-1] for line in lines if "serialnumber" in line]
    assert serial == ["${ro.serialno}"]
    assert "@SERIAL@" not in "\n".join(lines)


def test_the_ramdisk_s_own_init_file_starts_the_ring():
    # The build copies recovery/root into the ramdisk's root, and init imports this file as the recovery's own.
    init = (ROOT / "init.recovery.mt8519.rc").read_text()
    assert (
        "service cannoli-leds /sbin/sh /sbin/cannoli-leds.sh\n"
        "    disabled\n"
        "    seclabel u:r:recovery:s0\n"
        "\n"
        "on property:sys.usb.ffs.ready=1\n"
        "    start cannoli-leds\n"
    ) in init
    assert "/sys/devices/platform/mt_usb/cmode" not in init
    # The packer leaves the file as it is built, where it emptied it while the file held stock's writes, and refuses a
    # ramdisk whose file does not start the script, as prebuilt does
    assert "init.recovery.mt8519.rc" not in inspect.getsource(recovery)
    assert all(line in (ROOT / "init.recovery.mt8519.rc").read_bytes() for line in RING)
    assert (ROOT / "sbin" / "cannoli-leds.sh").read_bytes().startswith(b"#!/sbin/sh\n")
    script = ROOT / "sbin" / "cannoli-leds.sh"
    assert script.stat().st_mode & 0o111
    assert "sbin/cannoli-leds.sh" in REQUIRED
    assert "cannoli-leds" not in (ASSETS / "usb.rc").read_text()
    assert not (ASSETS / "leds.sh").exists()
