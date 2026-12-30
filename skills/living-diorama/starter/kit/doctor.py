import re
import shutil
import subprocess
import sys

import blend
from see import browser
from serve import FIRST, HOME


class Findings:
    def __init__(self):
        self.bad = 0

    def ok(self, text):
        print("ok      ", text)

    def note(self, text):
        print("note    ", text)

    def problem(self, text):
        self.bad += 1
        print("PROBLEM ", text)


def check_python(say):
    if sys.version_info < (3, 9):
        say.problem(f"Python is {sys.version.split()[0]}. This kit needs 3.9 or newer, from python.org.")
        return
    say.ok(f"Python {sys.version.split()[0]}")


def check_space(say):
    free = shutil.disk_usage(HOME).free / 1e9
    say.ok(f"{free:.0f} GB free on this disk") if free > 5 else say.problem(f"Only {free:.1f} GB is free. A finished scene can need 5 GB while it is made.")


def version_of(app):
    try:
        text = subprocess.run([app, "--version"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"Blender (\d+)\.(\d+)", text)
    return tuple(map(int, found.groups())) if found else None


def check_drawing(say):
    done = blend.quiet("kit/checkup.py")
    found = re.search(r"checkup card=(\S+) seconds=(\S+) bright=(\S+)", done)
    if not found or float(found[3]) <= 0:
        say.problem("Blender starts, but a small test picture failed. The end of its report:")
        print("\n".join("         " + line for line in done.strip().splitlines()[-6:]))
        print("         If Blender works by itself, a tool that runs commands in a closed box may be stopping it. Allow commands outside the box, then try again.")
        return
    if found[1] == "none":
        say.note("No graphics card can be used. Everything works, but a draft takes minutes and full pictures can take a day.")
        return
    say.ok(f"Blender draws with the graphics card ({found[1]}), test picture in {found[2]} seconds")


def check_blender(say):
    app = blend.find()
    if not app:
        say.problem("Blender was not found. It is free: https://www.blender.org/download/ . After installing, run this again. If it is in an unusual place, set BLENDER to the full path of the program.")
        return
    version = version_of(app)
    if not version:
        say.problem(f"The program at {app} did not answer like Blender.")
        return
    if version < (5, 0):
        say.problem(f"Blender is version {version[0]}.{version[1]}. This kit needs 5.0 or newer: https://www.blender.org/download/")
        return
    say.ok(f"Blender {version[0]}.{version[1]}")
    check_drawing(say)


def check_browser(say):
    found = browser()
    say.ok("a browser that can take pictures of the page") if found else say.note("No browser for pictures of the page was found. The person can open the page by hand instead.")


def main():
    say = Findings()
    for check in (check_python, check_space, check_blender, check_browser):
        check(say)
    say.ok(f"the page will use port {FIRST}, or the next free one")
    print("Everything needed is here." if not say.bad else f"{say.bad} problem{'s' if say.bad > 1 else ''} to fix first.")
    raise SystemExit(1 if say.bad else 0)


if __name__ == "__main__":
    main()
