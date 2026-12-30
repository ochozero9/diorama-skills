import os
import re
import shutil
import subprocess
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
PLACES = ("/Applications/Blender.app/Contents/MacOS/Blender", "~/Applications/Blender.app/Contents/MacOS/Blender", "/snap/bin/blender", "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe", "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe", "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe")
SHOWN = re.compile(r"^(rendering on|rendered |light |distance|warning|picture |packed |pack complete|part |visitor ready|model ready|built |pictures complete)")


def find():
    chosen = os.environ.get("BLENDER")
    if chosen:
        return chosen if Path(chosen).is_file() else None
    found = shutil.which("blender")
    return found or next((str(p) for p in (Path(p).expanduser() for p in PLACES) if p.is_file()), None)


def command(script, args):
    app = find()
    if not app:
        raise SystemExit("Blender was not found. Run ./diorama doctor to see what to do.")
    return [app, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--", *args]


def quiet(script, *args):
    done = subprocess.run(command(script, args), cwd=HOME, capture_output=True, text=True, errors="replace")
    return done.stdout + done.stderr


def told(line):
    print(line, end="", flush=True)


def run(script, args, log, wanted, show=told):
    lines = []
    with open(log, "w") as kept, subprocess.Popen(command(script, args), cwd=HOME, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as running:
        for line in running.stdout:
            kept.write(line)
            lines.append(line)
            if SHOWN.match(line):
                show(line)
    return any(line.startswith(wanted) for line in lines), lines


def reason(lines):
    said = [line.strip() for line in lines if re.match(r"\s*(\w+(\.\w+)*)?(Error|Exception|Interrupt)\b.*:", line) or line.startswith("Error:")]
    places = [m for m in (re.search(r'File "(.+)", line (\d+)', line) for line in lines) if m and "/scenes/" in m[1].replace("\\", "/")]
    where = f" It happened in {Path(places[-1][1]).name}, line {places[-1][2]}." if places else ""
    return (said[-1] if said else "Blender stopped without giving a reason.") + where
