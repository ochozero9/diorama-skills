import json
import shutil
import time

import blend
from blend import HOME
from new import option
from see import WAIT, visit

SHAPES = ("tall", "square", "wide")
RATE = 30
KNOWN = ("--shape=", "--seconds=", "--side=", "--silent")


def understood(flags):
    strange = [f for f in flags if not (f == "--silent" or f.startswith(KNOWN[:3]))]
    if strange:
        raise SystemExit(f"This is not understood: {' '.join(strange)}. Use {', '.join(KNOWN)}, such as --shape=wide.")


def asked(flags):
    understood(flags)
    shape, seconds, side = option(flags, "shape", "tall"), option(flags, "seconds", "12"), option(flags, "side", "")
    if shape not in SHAPES:
        raise SystemExit(f"Choose one of these shapes: {', '.join(SHAPES)}.")
    if not (seconds.isascii() and seconds.isdigit()) or not 6 <= int(seconds) <= 60:
        raise SystemExit("Choose whole seconds from 6 to 60, such as --seconds=12.")
    try:
        assert not side or 0 <= float(side) <= 1
    except (ValueError, AssertionError):
        raise SystemExit("--side is a number from 0 for the left to 1 for the right.")
    query = f"film={shape}&seconds={seconds}" + (f"&side={side}" if side else "") + ("&silent" if "--silent" in flags else "")
    return shape, int(seconds), query


def follower(folder, whole):
    seen = {"count": 0, "changed": time.time(), "told": 0}

    def going():
        count = sum(1 for _ in folder.glob("film-[0-9]*.jpg"))
        if count > seen["count"]:
            seen.update(count=count, changed=time.time())
        quarter = 4 * count // whole
        if quarter > seen["told"]:
            seen["told"] = quarter
            print(f"Drew {count} of {whole} pictures.", flush=True)
        return time.time() - seen["changed"] < WAIT

    return going


def film(scene, flags):
    about = scene.site / "scene.json"
    if not about.exists():
        raise SystemExit(f"{scene.name} has no pictures yet. Run ./diorama try {scene.name} first.")
    shape, seconds, query = asked(flags)
    folder = scene.build / "film"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    found = visit(scene.name, query, follower(folder, seconds * RATE))
    if found.get("error"):
        raise SystemExit(f"The page did not open: {found['error']}")
    target = HOME / f"{scene.name}-{shape}.mp4"
    fine, lines = blend.run("kit/reel.py", [str(folder), str(target), str(RATE)], scene.log, "reel ready")
    if not fine or not target.exists():
        raise SystemExit(f"The video was not made. {blend.reason(lines)} The whole report is in {scene.log.relative_to(HOME)}.")
    print("picture", (folder / "film-sheet.png").relative_to(HOME))
    print(f"The video {target} is ready: {seconds} seconds, {shape}, {target.stat().st_size / 1e6:.1f} MB. The picture above shows six moments of it.")
    if shape != "wide":
        print(f"It shows the part of the scene at --side={found['side']:.2f}. 0 is the left, 1 is the right.")
    if json.loads(about.read_text())["stage"] == "draft":
        print(f"warning: these are draft pictures. Run ./diorama render {scene.name} first")
    print("Nothing was posted.")
