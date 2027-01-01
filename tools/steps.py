"""How many instructions a program takes for a piece of its work. The number is the same on a busy machine, unlike a time.

On Linux the program counts its own, one at a time, between its opening of /mark/from and that of /mark/to: tools/steps.c is loaded before
it. macOS says how many instructions a program took in all, and the same work once and many times over gives the difference.
A virtual Mac may say nothing of them. Then `steps` raises NotCounted, which is no pass. On Linux it never does."""
import os
import re
import subprocess
import sys
from pathlib import Path


# What counts here.
COUNTER = {"darwin": "/usr/bin/time -l", "linux": "tools/steps.c"}.get(sys.platform, "nothing")


class NotCounted(Exception):
    """This machine does not count instructions, as a virtual one may not."""


class Unreadable(Exception):
    """A count is there and cannot be right, or cannot be read, or the program stopped before there was one."""


def stepped(args, cwd):
    if os.uname().machine != "x86_64":
        raise SystemExit("FAIL instructions are counted on Linux only for x86-64")
    library, told = Path(cwd).resolve() / "steps.so", Path(cwd).resolve() / "steps.txt"
    got = subprocess.run(["cc", "-shared", "-fPIC", "-O2", "-Wall", "-Werror", "-U_FORTIFY_SOURCE", Path(__file__).with_name("steps.c"), "-o", library], capture_output=True, text=True)
    if got.returncode != 0:
        raise SystemExit(f"FAIL tools/steps.c does not build: {got.stderr[-600:]}")
    told.unlink(missing_ok=True)
    got = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env={**os.environ, "LD_PRELOAD": str(library), "STEPS": str(told)})
    if got.returncode != 0 or not told.exists():
        raise Unreadable(f"the counted program ended with {got.returncode}, {'after' if told.exists() else 'before'} its second mark: {got.stderr.strip()[-300:]!r}")
    return int(told.read_text().split("\n")[0].removeprefix("all "))


def counted(said):
    """The count in what `/usr/bin/time -l` said. It leaves out a counter that is 0, and a virtual machine may have none of the processor's.
    So with neither instructions nor cycles nothing counts here, and with only one of them something is wrong."""
    lines = re.findall(r"(?m)^\s*(\S*)\s*instructions retired$", said)
    if not lines and "cycles elapsed" not in said and re.search(r"(?m)^\s*\d+\s+maximum resident set size$", said):
        raise NotCounted("/usr/bin/time -l gives neither instructions nor cycles on this machine")
    if len(lines) != 1 or not lines[0].isdecimal() or int(lines[0]) == 0:
        raise Unreadable(f"/usr/bin/time -l gives no count that can be used: {said[-300:]!r}")
    return int(lines[0])


def retired(args, cwd):
    """Of three runs the least: the system adds what it does for the program."""
    got = [subprocess.run(["/usr/bin/time", "-l", *args], cwd=cwd, capture_output=True, text=True) for _ in range(3)]
    for x in got:
        if x.returncode != 0:
            raise Unreadable(f"the counted program ended with {x.returncode}: {x.stderr.strip()[-300:]!r}")
    return min(counted(x.stderr) for x in got)


def steps(args, cwd, turns=3000):
    """Instructions for one turn of the work; the last argument of the program is the number of turns. macOS takes the mean of `turns`."""
    if sys.platform == "darwin":
        each = (retired([*args, str(turns + 1)], cwd) - retired([*args, "1"], cwd)) // turns
    else:
        each = stepped([*args, "1"], cwd)
    if each <= 0:
        raise Unreadable(f"{each} instructions for one turn")
    return each
