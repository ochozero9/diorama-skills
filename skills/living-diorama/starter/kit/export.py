import json
import re
import shutil

import onefile
from blend import HOME

SITE, OUT = HOME / "site", HOME / "online"
NOT_ONLINE = shutil.ignore_patterns("frame*", "hands.js", "view.js", "see.js", "film.js", "model.*", ".*")


def dressed(meta, name):
    page = json.loads((SITE / "code" / "hours.json").read_text())[meta["hour"]]["page"]
    colors = "".join(f"--{key}:{value};" for key, value in page.items())
    title = re.search(r"""^\s*title:\s*(["'`])(.+?)\1""", (SITE / name / "scene.js").read_text(), re.M)
    head = f'<style>:root{{{colors}--shape:{meta["aspect"]}}}</style>\n    <link rel="preload" as="image" href="./{name}/still.webp?v={meta["stamp"]}" />\n  </head>'
    text = (SITE / "index.html").read_text().replace("</head>", head, 1)
    return text.replace("<title>A small world</title>", f"<title>{title[2]}</title>") if title else text


def doubts(name, meta):
    text = (SITE / name / "scene.js").read_text()
    if meta["stage"] == "draft":
        yield f"these are draft pictures. Run ./diorama render {name} first"
    if "Untitled" in text or "Describe the place" in text:
        yield f"the title or the description in site/{name}/scene.js is still the empty one"


def main(name):
    if not (SITE / name / "scene.json").exists():
        raise SystemExit(f"{name} has no pictures yet. Run ./diorama try {name} first.")
    if not (SITE / name / "still.webp").exists():
        raise SystemExit(f"The still picture is missing. A phone shows it while the scene loads. Run ./diorama see {name} first.")
    meta = json.loads((SITE / name / "scene.json").read_text())
    if OUT.exists():
        shutil.rmtree(OUT)
    for part in ("code", name):
        shutil.copytree(SITE / part, OUT / part, ignore=NOT_ONLINE)
    (OUT / "index.html").write_text(dressed(meta, name))
    (OUT / "scenes.js").write_text(f'export default ["{name}"];\n')
    single = HOME / f"{name}.html"
    size = onefile.write(OUT, name, single)
    whole = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    small = sum(p.stat().st_size for p in (OUT / name / "small").glob("*"))
    twins = sum((OUT / name / p.name).stat().st_size for p in (OUT / name / "small").glob("*"))
    print(f"The folder {OUT} is ready. A computer loads about {(whole - small) / 1e6:.1f} MB, a phone about {(whole - twins) / 1e6:.1f} MB.")
    print(f"The file {single} is the same page in one file of {size / 1e6:.1f} MB. A double-click opens it, without internet.")
    for doubt in doubts(name, meta):
        print("warning:", doubt)
    print("Nothing was put online.")
