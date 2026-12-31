import json
import os
import subprocess
import sys
import time

import blend
import doctor
import export
import film
import new
import see
import serve
from blend import HOME

USAGE = """./diorama doctor             check that this computer has what is needed
./diorama new <name>         start a scene. Add --hour=night, dawn, day or evening,
                             or --like=<example> to start from a finished one
./diorama look <name>        fast draft with every light apart, one picture to look at
./diorama look <name> --fast the same view in one go, for checking shapes
./diorama close <name> x,y,z[,distance]   look at one spot from nearby
./diorama visitor <name>     make the moving parts
./diorama model <name>       make the rough 3D copy for the framing page
./diorama try <name>         draft pictures for the live page
./diorama render <name>      full quality pictures. It runs in the background
./diorama status <name>      how far the full pictures are. Add --wait to wait up to 100 seconds
./diorama see <name>         take pictures of the live page and check it
./diorama serve [--phone]    open the pages on this computer
./diorama export <name>      copy the finished page to the folder "online"
./diorama film <name>        a short video of the page for social media. Add --shape=tall, square
                             or wide, --seconds=12, --side=0 to 1, or --silent

look, try and render take --only=lamps,sky to redo some lights."""

ENOUGH_LOOKS, ENOUGH_PARTS = 6, 700


class Scene:
    def __init__(self, name):
        self.name = name
        self.home = HOME / "scenes" / name
        self.script = self.home / "scene.py"
        if not name or not self.script.exists():
            known = ", ".join(sorted(p.parent.name for p in (HOME / "scenes").glob("*/scene.py")))
            raise SystemExit(f'There is no scene called "{name}". The scenes here are: {known}.')
        self.build = self.home / "build"
        self.build.mkdir(exist_ok=True)
        self.site = HOME / "site" / name
        self.log = self.build / "last.log"

    def blender(self, script, args, wanted):
        fine, lines = blend.run(script, args, self.log, wanted)
        if fine:
            return
        raise SystemExit(f"Stopped. {blend.reason(lines)} The whole report is in {self.log.relative_to(HOME)}.")

    def busy(self):
        note = self.build / "render.json"
        if not note.exists():
            return None
        about = json.loads(note.read_text())
        return about if alive(about["pid"]) else None


def alive(pid):
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def passes(scene, stage, only):
    began = time.time()
    for side in ([], ["--behind"]):
        for attempt in range(3):
            fine, lines = blend.run(scene.script, [*stage, *side, *only, f"--since={began}"], scene.log, "pictures complete")
            if fine:
                break
            why = blend.reason(lines)
            if attempt == 2 or not any(line.startswith("rendered") for line in lines) and "Error" in why:
                raise SystemExit(f"Stopped. {why} The whole report is in {scene.log.relative_to(HOME)}.")
            print("Some pictures are missing. Trying again.", flush=True)
    print(f"All pictures are made, in {time.time() - began:.0f} seconds.", flush=True)


def look(scene, flags):
    if "--fast" in flags:
        scene.blender(scene.script, ["--close="], "pictures complete")
        scene.blender("kit/preview.py", [str(scene.build), "fast", str(scene.build / "draft.png")], "picture ")
        looked(scene)
        return
    scene.blender(scene.script, ["--draft", *flags], "pictures complete")
    scene.blender("kit/preview.py", [str(scene.build), "draft", str(scene.build / "draft.png")], "picture ")
    looked(scene)


def looked(scene):
    note = scene.build / "looks.txt"
    count = int(note.read_text()) + 1 if note.exists() else 1
    note.write_text(str(count))
    print(f"This is draft {count}. Open the picture now, before you change or say anything, and write down three things that look wrong.")


def doubts(scene):
    note, about = scene.build / "looks.txt", next((p for p in (scene.build / "scene-draft.json", scene.build / "scene-fast.json") if p.exists()), None)
    count = int(note.read_text()) if note.exists() else 0
    parts = json.loads(about.read_text()).get("parts") if about else None
    if count < ENOUGH_LOOKS:
        yield f"You looked at {count} drafts of the place. Good ones took {ENOUGH_LOOKS} or more. Run ./diorama look {scene.name} --fast, open the picture, and improve what looks wrong."
    if parts is not None and parts < ENOUGH_PARTS:
        yield f"The place has {parts} built parts. Under {ENOUGH_PARTS} it looks like toy blocks."


def close(scene, flags):
    try:
        numbers = [float(v) for v in flags[0].split(",")]
        spot = [*numbers, 6.0] if len(numbers) == 3 else numbers
        assert len(spot) == 4
    except (IndexError, ValueError, AssertionError):
        raise SystemExit(f"Give a place in the scene, such as: ./diorama close {scene.name} 0,2,1.5")
    scene.blender(scene.script, ["--close=" + ",".join(map(str, spot))], "pictures complete")
    scene.blender("kit/preview.py", [str(scene.build), "fast", str(scene.build / "close.png")], "picture ")


def visitor(scene, flags):
    if not (scene.home / "visitor.py").exists():
        raise SystemExit(f"There is no visitor.py in scenes/{scene.name} yet. references/page.md explains how to make one.")
    scene.blender("kit/visitor.py", [scene.name], "visitor ready")


def model(scene, flags):
    scene.blender(scene.script, ["--model"], "model ready")
    print(f"Framing page: run ./diorama serve and open /frame.html?scene={scene.name}")


def pack(scene, stage):
    scene.blender("kit/pack.py", [str(scene.build), stage, str(scene.site)], "pack complete")


def attempt(scene, flags):
    passes(scene, ["--draft"], flags)
    pack(scene, "draft")
    print(f"Next: ./diorama see {scene.name}")


def render(scene, flags):
    if scene.busy():
        raise SystemExit(f"The full pictures of {scene.name} are being made already. See ./diorama status {scene.name}")
    found = [] if "--anyway" in flags else list(doubts(scene))
    if found:
        raise SystemExit("\n".join(["Not started yet:", *found, "If the person is happy with it as it is, add --anyway."]))
    flags = [f for f in flags if f != "--anyway"]
    log = open(scene.build / "render.log", "w")
    ready = scene.build / "render-done.txt"
    ready.unlink(missing_ok=True)
    apart = {"creationflags": 0x00000208} if os.name == "nt" else {"start_new_session": True}
    going = subprocess.Popen([sys.executable, str(HOME / "kit" / "run.py"), "render-now", scene.name, *flags], cwd=HOME, stdin=subprocess.DEVNULL, stdout=log, stderr=log, **apart)
    (scene.build / "render.json").write_text(json.dumps({"pid": going.pid, "began": time.time()}))
    print(f"Started in the background. It goes on when this window closes. Follow it with: ./diorama status {scene.name}")


def render_now(scene, flags):
    passes(scene, [], flags)
    pack(scene, "full")
    (scene.build / "render-done.txt").write_text("done")


def progress(scene, about):
    groups = scene.build / "scene-full.json"
    count = len(json.loads(groups.read_text())["groups"]) if groups.exists() else 0
    done = [p for p in scene.build.glob("full-*.exr") if p.stat().st_mtime > about["began"]]
    behind = sum(p.name.startswith("full-behind") for p in done)
    share = (len(done) - behind + 0.3 * behind) / (1.3 * count) if count else 0
    spent = time.time() - about["began"]
    left = f", about {max(1, round(spent * (1 - share) / share / 60))} minutes left" if share > 0.1 else ""
    return f"Working: {len(done)} of {2 * count or '?'} pictures after {spent / 60:.0f} minutes{left}."


def status(scene, flags):
    until = time.time() + (100 if "--wait" in flags else 0)
    while scene.busy() and time.time() < until:
        time.sleep(2)
    about = scene.busy()
    if about:
        print(progress(scene, about))
    elif (scene.build / "render-done.txt").exists():
        print(f"Finished. Next: ./diorama see {scene.name}")
    elif (scene.build / "render.log").exists():
        raise SystemExit("It stopped before the end:\n" + "\n".join((scene.build / "render.log").read_text().splitlines()[-4:]))
    else:
        print(f"Full pictures were not started. Use ./diorama render {scene.name}")


SCENE_WORK = {"look": look, "close": close, "visitor": visitor, "model": model, "try": attempt, "render": render, "render-now": render_now, "status": status, "film": film.film, "see": lambda scene, flags: see.see(scene.name)}

OTHER_WORK = {
    "doctor": lambda name, flags: doctor.main(),
    "new": new.main,
    "export": lambda name, flags: export.main(Scene(name).name),
    "serve": lambda name, flags: serve.serve("--phone" in flags),
}


def main():
    task, *rest = sys.argv[1:] or ["help"]
    name = next((a for a in rest if not a.startswith("-")), "")
    flags = [a for a in rest if a != name]
    if task in SCENE_WORK:
        SCENE_WORK[task](Scene(name), flags)
    elif task in OTHER_WORK:
        OTHER_WORK[task](name, flags)
    else:
        print(USAGE)
        raise SystemExit(0 if task in ("help", "--help", "-h") else f'\nThere is no command "{task}".')


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped.")
