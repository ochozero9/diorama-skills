import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from serve import HERE, HOME, SITE, Page, opened

WAIT = 100
KNOWN = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge", "brave-browser")
APPS = ("Chromium", "Google Chrome", "Microsoft Edge", "Brave Browser")


def installed():
    for cache in ("Library/Caches/ms-playwright", ".cache/ms-playwright"):
        yield from sorted(Path.home().joinpath(cache).glob("chromium_headless_shell-*/*/*headless*shell"), reverse=True)
    for name in KNOWN:
        found = shutil.which(name)
        if found:
            yield Path(found)
    for app in APPS:
        yield Path(f"/Applications/{app}.app/Contents/MacOS/{app}")


def browser():
    chosen = os.environ.get("DIORAMA_BROWSER")
    if chosen and not Path(chosen).is_file():
        raise SystemExit(f"DIORAMA_BROWSER points to {chosen}, and there is no program there.")
    return Path(chosen) if chosen else next((p for p in installed() if p.is_file()), None)


def launch(program, address, folder):
    drawing = ["--use-angle=metal"] if platform.system() == "Darwin" else ["--enable-unsafe-swiftshader"]
    flags = ["--headless", "--remote-debugging-port=0", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={folder}", *drawing]
    return subprocess.Popen([str(program), *flags, address], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def close(running):
    if not running:
        return
    running.terminate()
    try:
        running.wait(5)
    except subprocess.TimeoutExpired:
        running.kill()


def report(name, found, began):
    if found.get("error"):
        raise SystemExit(f"The page did not open: {found['error']}")
    for picture in sorted((HOME / "scenes" / name / "build" / "see").glob("*.png")):
        if picture.stat().st_mtime >= began:
            print("picture", picture.relative_to(HOME))
    for note in found["notes"]:
        print("warning:", note)
    if not (SITE / name / "still.webp").exists():
        raise SystemExit("The still picture is missing.")
    print("The page works. Look at each picture above." if not found["notes"] else "The page opens. Fix the warnings, then look again.")


def visit(name, query, going):
    found, ready = {}, threading.Event()

    def done(notes):
        found.update(notes)
        ready.set()

    server = opened(HERE, type("Watching", (Page,), {"done": staticmethod(done)}))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://localhost:{server.server_address[1]}/?scene={name}&{query}"
    program = browser()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        running = launch(program, address, folder) if program else None
        if not program:
            print(f"No browser was found that can run hidden. Open this address in any browser within {WAIT} seconds: {address}", flush=True)
        while not ready.wait(1) and going():
            pass
        close(running)
    if not ready.is_set():
        raise SystemExit(f"The page did nothing new for {WAIT} seconds. Run ./diorama serve, open the page, and read its console.")
    return found


def see(name):
    if not (SITE / name / "scene.json").exists():
        raise SystemExit(f"{name} has no pictures yet. Run ./diorama try {name} first.")
    began = time.time() - 1
    report(name, visit(name, "see", lambda: time.time() < began + WAIT), began)


if __name__ == "__main__":
    see(sys.argv[-1])
