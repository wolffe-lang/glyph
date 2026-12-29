"""The most memory that a program held, as the system says once it has ended: `ru_maxrss`, which is bytes on macOS and KiB on Linux."""
import sys

EACH = 1 if sys.platform == "darwin" else 1024


def over(peak, most):
    """What is wrong with a peak where at most so many MiB may be held; nothing if it is empty. Every program holds some,
    so a peak of 0 is no measurement, and what was not measured is not within its bounds."""
    if peak <= 0:
        return "nothing says how much memory it held"
    held = peak * EACH >> 20
    return f"{held} MiB of memory, more than {most}" if held > most else ""


def told(text):
    """What a program said before the last line, and the peak in that, which is `peak NUMBER`; 0 if there is none."""
    before, mark, peak = text.rpartition("peak ")
    return (before, int(peak)) if mark and peak.strip().isdecimal() else (text, 0)
