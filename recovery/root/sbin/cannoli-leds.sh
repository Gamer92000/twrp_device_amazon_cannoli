#!/sbin/sh
# What the light ring shows once TWRP has started on this Dot, in place of the kernel's own boot animation.
#
# The ring is twelve RGB LEDs behind a controller that is not read. The device tree lists three for it, lp5036@31,
# is31fl3246@31 and aw21036@36, each disabled, each with twelve LEDs under it, labelled ledmod_0 to ledmod_11 with
# boot-anim as the trigger of each, and the stock U-Boot is taken to enable the board's own before it starts the kernel,
# by a bitfield that selects the hardware config. The kernel is taken to give each LED a directory under
# /sys/class/leds, named for its label after the controller's name or by the label alone, as on every Echo where they
# have been read, with red, green and blue, a brightness over all three, and a trigger. The device tree lists
# controllers for a clock display too, with one LED labelled frame_N under each: nothing here touches those. Nothing in
# recovery took the ring over, so it played the kernel's animation for as long as recovery ran. This takes it over:
# init starts it when adbd is ready, and again if it ends.
#
# The first word names the look and the second the colour, as red,green,blue from 0 to 255 each. TWRP's orange
# is the colour if none is given, and fill the look.
#   fill     the ring lights, one LED after another, and stays lit
#   breathe  the same, then the whole ring swells and fades, three seconds a breath
#   pulse    the whole ring, on for half a second and dark for one and a half
#   chase    a comet of three going round
#   off      dark, with the boot animation off
#
# Init starts this with its output on /dev/null, so what it says goes to a log as well: cannoli-leds.log under $TMPDIR,
# which is /tmp as init leaves it. A shell by hand gets each message itself. adbd gives its shells a TMPDIR that
# recovery does not have, and where there is none, nothing is logged.
# The two variables are for a run on a computer, with a ring of files in place of the LEDs: init sets neither.
exec 3>&2
if [ -d "${TMPDIR:-/tmp}" ]; then
    exec >>"${TMPDIR:-/tmp}/cannoli-leds.log" 2>&1
    logged=yes
fi
say() {
    echo "$1" >&3
    [ -n "${logged:-}" ] && echo "$1"
}


LEDS=${LEDS:-/sys/class/leds}
NUMBERS="0 1 2 3 4 5 6 7 8 9 10 11"
RED=255
GREEN=127
BLUE=0
# One breath, from dark to full and back, in steps short enough to read as smooth.
BREATH="0 1 2 4 6 9 12 16 20 25 31 37 45 53 62 72 84 96 110 124 140 157 176 196 216 238 255 238 216 196 176 157 140 124 110 96 84 72 62 53 45 37 31 25 20 16 12 9 6 4 2 1 0"

look=${1:-fill}
case $2 in
"") ;;
*,*,*)
    RED=${2%%,*}
    rest=${2#*,}
    GREEN=${rest%%,*}
    BLUE=${rest#*,}
    ;;
*)
    say "Not a colour: $2. Give red,green,blue."
    exit 1
    ;;
esac
case $look in
fill | breathe | pulse | chase | off) ;;
*)
    say "Unknown look: $look. Give fill, breathe, pulse, chase or off."
    exit 1
    ;;
esac

# For as long as recovery does. Init starts a service again that ends, so a script with nothing to show stays, and says
# what it has to say the once.
stay() {
    while :; do sleep 3600; done
}

# The controller the kernel names the ring's LEDs after, ending in the colon before an LED's label, or in the slash
# where the kernel names an LED by its label alone. Every controller that names an LED ledmod_0 is found, and the first
# is taken: LP5036, which drives the ring of every Echo whose ring's controller has been read, and after it the rest in
# name order. Where there is none, what the kernel does name is said, for the next run.
controllers=
for led in "$LEDS/lp5036:ledmod_0" "$LEDS"/*:ledmod_0 "$LEDS"/ledmod_0; do
    [ -d "$led" ] || continue
    case " $controllers " in
    *" ${led%ledmod_0} "*) ;;
    *) controllers="$controllers ${led%ledmod_0}" ;;
    esac
done
set -- $controllers
if [ $# -eq 0 ]; then
    say "No light ring under $LEDS, which holds: $(ls "$LEDS" 2>/dev/null | tr '\n' ' ')"
    stay
fi
[ $# -eq 1 ] || say "More than one controller under $LEDS names an LED ledmod_0:$controllers. Taking the first."
RING=$1

# The animation off, the colour set and the LED dark: twelve times over. Where the controller names fewer than twelve,
# that is said, and the LEDs it does name are left as this has taken them.
for n in $NUMBERS; do
    led="$RING"ledmod_$n
    if [ ! -d "$led" ]; then
        say "The controller under $RING names no LED ledmod_$n, so the ring is left as far as ledmod_$((n - 1))."
        stay
    fi
    echo none > "$led/trigger"
    echo 0 > "$led/brightness"
    echo "$RED" > "$led/red"
    echo "$GREEN" > "$led/green"
    echo "$BLUE" > "$led/blue"
done

# One brightness for all twelve.
ring() {
    for n in $NUMBERS; do
        echo "$1" > "$RING"ledmod_$n/brightness
    done
}

# The ring lights, one LED after another, four fifths of a second in all.
fill() {
    for n in $NUMBERS; do
        echo 255 > "$RING"ledmod_$n/brightness
        sleep 0.07
    done
}

# Every look runs for as long as recovery does, so init has nothing to start again.
case $look in
fill | breathe | pulse)
    fill
    ;;
esac
case $look in
off | fill)
    stay
    ;;
breathe)
    while :; do
        for level in $BREATH; do
            ring "$level"
            sleep 0.055
        done
    done
    ;;
pulse)
    while :; do
        ring 255
        sleep 0.5
        ring 0
        sleep 1.5
    done
    ;;
chase)
    while :; do
        for n in $NUMBERS; do
            echo 255 > "$RING"ledmod_$n/brightness
            echo 170 > "$RING"ledmod_$((n == 0 ? 11 : n - 1))/brightness
            echo 85 > "$RING"ledmod_$((n == 0 ? 10 : n == 1 ? 11 : n - 2))/brightness
            echo 0 > "$RING"ledmod_$((n == 0 ? 9 : n == 1 ? 10 : n == 2 ? 11 : n - 3))/brightness
            sleep 0.11
        done
    done
    ;;
esac
