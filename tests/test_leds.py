"""The light ring's script, read and run on a ring of files in place of the LEDs."""

import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "recovery/root/sbin/cannoli-leds.sh"
ASSETS = SCRIPT.parents[3] / "cannoli_twrp/assets"
AS_BOOT_ANIM = "boot-anim"
CONTROLLERS = ("lp5036", "is31fl3246", "aw21036")
LOG = "cannoli-leds.log"
NUMBERS = tuple(range(12))
OTHERS = ("brownie", "cheesecake", "laser")


def leds(ring: Path, controller: str) -> list[Path]:
    # The ring's twelve LEDs as `controller` names them, or as the kernel names them by their labels alone where
    # none is given.
    name = f"{controller}:ledmod_" if controller else "ledmod_"
    return [ring / (name + str(n)) for n in NUMBERS]


def display_of_files(path: Path) -> list[Path]:
    # What the device tree lists for a clock display: one LED labelled frame_0 under a controller of each kind, as
    # files in place of it. Its triggers are returned, to be found as they were.
    triggers = []
    for controller in CONTROLLERS:
        (path / f"{controller}:frame_0").mkdir(parents=True)
        triggers.append(path / f"{controller}:frame_0" / "trigger")
        triggers[-1].write_text(f"{AS_BOOT_ANIM}\n")
    return triggers


def ring_of_files(path: Path, *controllers: str) -> Path:
    # Twelve directories of files in place of the LEDs, under each controller named: what the script writes is
    # what a file then holds.
    for controller in controllers:
        for led in leds(path, controller):
            led.mkdir(parents=True)
            for name in ("trigger", "brightness", "red", "green", "blue"):
                (led / name).write_text(
                    f"{AS_BOOT_ANIM}\n" if name == "trigger" else "0\n"
                )
    return path


def shown(ring: Path, controller: str, name: str) -> list[str]:
    return [(led / name).read_text().strip() for led in leds(ring, controller)]


def taken(ring: Path, controller: str) -> bool:
    # Whether the script has set every LED's colour, the last write it makes on each before its look begins.
    return shown(ring, controller, "green") == ["127"] * len(NUMBERS)


def logged(where: Path) -> list[str]:
    # What the script has said in its log, as lines, and nothing before it has any.
    try:
        return (where / LOG).read_text().splitlines()
    except FileNotFoundError:
        return []


def plays(ring, where, *arguments, tmpdir=None, until=None):
    # Run the script on the ring of files until `until` holds, or until it ends: its status where it ended and
    # None where it was stopped. What it says on the shell is left in `where`/shell, and its log where `tmpdir`
    # says.
    with (where / "shell").open("a") as shell:
        process = subprocess.Popen(
            ["sh", str(SCRIPT), *arguments],
            env={
                "LEDS": str(ring),
                "PATH": os.environ["PATH"],
                "TMPDIR": str(tmpdir or where),
            },
            start_new_session=True,
            stderr=shell,
            stdout=shell,
        )
        # Read between two of the script's writes: a stop at a fixed time can land in one, and a slow runner
        # may not have got that far.
        deadline = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < deadline:
            if until is not None and until():
                break
            time.sleep(0.01)
        ended = process.poll() is not None
        if not ended:
            try:
                os.killpg(
                    process.pid, signal.SIGKILL
                )  # the script, and the sleep it is in
            except ProcessLookupError:
                pass  # it ended between the look and the signal
        status = process.wait()
    return status if ended else None


@pytest.mark.parametrize("controller", CONTROLLERS + ("",))
def test_the_ring_is_taken_over_under_whichever_controller_names_it(
    tmp_path, controller
):
    # The device tree lists three controllers for the ring, and the kernel's names under them are read from none:
    # the script goes by the LEDs' labels, with the animation off and TWRP's orange set, and leaves a display's
    # LEDs, labelled otherwise, alone.
    ring = ring_of_files(tmp_path / "leds", controller)
    display = display_of_files(ring)
    plays(ring, tmp_path, "fill", until=lambda: taken(ring, controller))
    assert shown(ring, controller, "trigger") == ["none"] * len(NUMBERS)
    assert shown(ring, controller, "red") == ["255"] * len(NUMBERS)
    assert shown(ring, controller, "green") == ["127"] * len(NUMBERS)
    assert shown(ring, controller, "blue") == ["0"] * len(NUMBERS)
    assert [each.read_text().strip() for each in display] == [AS_BOOT_ANIM] * len(
        CONTROLLERS
    )


@pytest.mark.parametrize(
    ("found", "taken_first"),
    [(("aw21036", "lp5036"), "lp5036"), (("is31fl3246", "aw21036"), "aw21036")],
    ids=["the-controller-read-on-every-ring", "name-order"],
)
def test_where_more_controllers_than_one_name_the_leds_the_first_is_taken(
    tmp_path, found, taken_first
):
    ring = ring_of_files(tmp_path / "leds", *found)
    other = [name for name in found if name != taken_first]
    plays(ring, tmp_path, "fill", until=lambda: taken(ring, taken_first))
    assert shown(ring, taken_first, "trigger") == ["none"] * len(NUMBERS)
    for name in other:
        assert shown(ring, name, "trigger") == [AS_BOOT_ANIM] * len(NUMBERS)
    said = (tmp_path / LOG).read_text()
    assert "More than one controller under" in said and "names an LED ledmod_0:" in said
    assert said.rstrip().endswith("Taking the first.")


def test_where_no_controller_names_the_leds_nothing_is_written(tmp_path):
    # A Dot with the clock display's controllers alone named: what the kernel names is said, the once, and the
    # script stays, since init would start it again were it to end
    leds_ = tmp_path / "leds"
    display = display_of_files(leds_)
    said = (
        f"No light ring under {leds_}, which holds: aw21036:frame_0 is31fl3246:frame_0"
        " lp5036:frame_0 "
    )
    plays(leds_, tmp_path, "fill", until=lambda: logged(tmp_path) == [said])
    assert logged(tmp_path) == [said]
    assert [each.read_text().strip() for each in display] == [AS_BOOT_ANIM] * len(
        CONTROLLERS
    )


def test_where_the_controller_names_fewer_than_twelve_leds_it_is_said_once(tmp_path):
    # The LEDs there are have been taken over when the first missing one is met: that is said, the once, and the
    # script stays
    ring = ring_of_files(tmp_path / "leds", "lp5036")
    shutil.rmtree(ring / "lp5036:ledmod_5")
    said = (
        f"The controller under {ring / 'lp5036:'} names no LED ledmod_5, so the ring"
        " is left as far as ledmod_4."
    )
    plays(ring, tmp_path, "fill", until=lambda: logged(tmp_path) == [said])
    assert logged(tmp_path) == [said]
    # The triggers of the first seven LEDs the tree names, the sixth being gone: five taken over, the seventh as it was
    triggers = [
        (led / "trigger").read_text().strip()
        for led in leds(ring, "lp5036")[:7]
        if led.exists()
    ]
    assert triggers == ["none"] * 5 + [AS_BOOT_ANIM]


def test_the_ring_fills_in_twrp_s_orange_and_stays_lit(tmp_path):
    ring = ring_of_files(tmp_path / "leds", "lp5036")
    plays(
        ring,
        tmp_path,
        "fill",
        until=lambda: set(shown(ring, "lp5036", "brightness")) == {"255"},
    )
    assert shown(ring, "lp5036", "brightness") == ["255"] * len(NUMBERS)


def test_an_off_ring_is_dark_with_the_animation_off(tmp_path):
    ring = ring_of_files(tmp_path / "leds", "lp5036")
    plays(ring, tmp_path, "off", until=lambda: taken(ring, "lp5036"))
    assert shown(ring, "lp5036", "brightness") == ["0"] * len(NUMBERS)
    assert shown(ring, "lp5036", "trigger") == ["none"] * len(NUMBERS)


def test_a_shell_of_adbd_with_no_directory_to_log_in_still_takes_the_ring_over(
    tmp_path,
):
    # adbd gives its shells a TMPDIR that recovery does not have
    ring = ring_of_files(tmp_path / "leds", "lp5036")
    nowhere = tmp_path / "nowhere"
    plays(ring, tmp_path, "fill", tmpdir=nowhere, until=lambda: taken(ring, "lp5036"))
    assert shown(ring, "lp5036", "trigger") == ["none"] * len(NUMBERS)
    assert not nowhere.exists()


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        (("blink",), "Unknown look: blink. Give fill, breathe, pulse, chase or off."),
        (("fill", "red"), "Not a colour: red. Give red,green,blue."),
    ],
)
def test_a_look_or_a_colour_that_is_not_one_leaves_the_ring_alone(
    tmp_path, arguments, said
):
    ring = ring_of_files(tmp_path / "leds", "lp5036")
    assert plays(ring, tmp_path, *arguments) == 1
    assert said in (tmp_path / "shell").read_text()
    assert shown(ring, "lp5036", "trigger") == [AS_BOOT_ANIM] * len(NUMBERS)


def test_the_ring_script_is_for_the_dot_s_twelve_leds():
    text = SCRIPT.read_text()
    assert text.startswith("#!/sbin/sh\n")
    assert LOG in text
    assert 'NUMBERS="0 1 2 3 4 5 6 7 8 9 10 11"' in text
    for controller in CONTROLLERS:
        assert controller in text
    for other in OTHERS:
        assert other not in text.lower()
    for asset in ("usb.rc", "bind.sh"):
        said = (ASSETS / asset).read_text().lower()
        for other in OTHERS:
            assert other not in said
