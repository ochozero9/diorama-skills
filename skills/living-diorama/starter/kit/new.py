import re
import shutil

from blend import HOME

START = HOME / "kit" / "start"
HOURS = ("night", "dawn", "day", "evening")
NOT_COPIED = shutil.ignore_patterns("build", "photos", "__pycache__")


def option(flags, name, usual):
    return next((f.split("=", 1)[1] for f in flags if f.startswith(f"--{name}=")), usual)


def check(name, hour, like):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or name in ("code", "small"):
        raise SystemExit("Use small letters, numbers and hyphens for the name, such as my-street.")
    if (HOME / "scenes" / name).exists() or (HOME / "site" / name).exists():
        raise SystemExit(f"{name} already exists. Nothing was changed.")
    if hour not in HOURS:
        raise SystemExit(f"Choose one of these hours: {', '.join(HOURS)}.")
    if like and not (HOME / "scenes" / like / "scene.py").exists():
        raise SystemExit(f'There is no scene called "{like}" to start from.')


def main(name, flags):
    hour, like = option(flags, "hour", "day"), option(flags, "like", "")
    check(name, hour, like)
    home, site = HOME / "scenes" / name, HOME / "site" / name
    if like:
        shutil.copytree(HOME / "scenes" / like, home, ignore=NOT_COPIED)
    else:
        home.mkdir(parents=True)
        (home / "scene.py").write_text((START / "scene.py").read_text().replace("HOUR_HERE", hour))
    (home / "photos").mkdir()
    site.mkdir()
    shutil.copy((HOME / "site" / like if like else START) / "scene.js", site / "scene.js")
    listed = HOME / "site" / "scenes.js"
    listed.write_text(listed.read_text().replace("]", f', "{name}"]', 1))
    print(f"Started {name}. Put the photos in scenes/{name}/photos. They never go online.")
    print(f"The place is scenes/{name}/scene.py, and what the page says and does is site/{name}/scene.js.")
    print(f"Next: ./diorama look {name}")
