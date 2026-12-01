import pytest

from cannoli_twrp.images import ASSETS, recovery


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
