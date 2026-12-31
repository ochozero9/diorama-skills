import base64
import json
import re
from pathlib import Path

KINDS = {".webp": "image/webp", ".png": "image/png", ".json": "application/json", ".bin": "application/octet-stream"}
SOUNDS = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".ogg": "audio/ogg"}
IMPORT = re.compile(r'^import (?:(\w+)|\* as (\w+)|(\{[^}]*\})) from "([^"]+)";$', re.M)
EXPORT = re.compile(r"^export (?:async )?(?:const|let|function\*?|class) (\w+)", re.M)


def data(raw, kind):
    return f"data:{kind};base64,{base64.b64encode(raw).decode()}"


class Bundle:
    def __init__(self, site, name):
        self.site, self.name = site, name
        self.done, self.text = [], []

    def bound(self, found):
        whole, star, some, path = found.groups()
        key = self.unit((self.here.parent / path).resolve())
        if whole:
            return f"const {whole} = units[{key!r}].default;"
        return f"const {star or some.replace(' as ', ': ')} = units[{key!r}];"

    def unit(self, path):
        key = path.relative_to(self.site.resolve()).as_posix()
        if key in self.done:
            return key
        before, self.here = getattr(self, "here", None), path
        code = IMPORT.sub(self.bound, path.read_text())
        self.here = before
        code = re.sub(r"import\(`\.\./\$\{name\}/scene\.js`\)", f'units["{self.name}/scene.js"]', code)
        code = re.sub(r'import\("\./(see|film)\.js"\)', "null", code)
        given = EXPORT.findall(code)
        code = re.sub(r"^export default ", "const theDefault = ", code, flags=re.M)
        code = re.sub(r"^export ", "", code, flags=re.M)
        given += ["default: theDefault"] if "const theDefault" in code else []
        self.done.append(key)
        self.text.append(f"units[{key!r}] = (() => {{\n{code}\nreturn {{ {', '.join(given)} }};\n}})();")
        return key


def pictures(site, name):
    meta = json.loads((site / name / "scene.json").read_text())
    kept = {f"./{name}/scene.json": data(json.dumps({**meta, "small": False}).encode(), KINDS[".json"])}
    kept["./code/hours.json"] = data((site / "code" / "hours.json").read_bytes(), KINDS[".json"])
    for path in sorted((site / name).rglob("*")):
        kind = {**KINDS, **SOUNDS}.get(path.suffix)
        inner = path.relative_to(site / name)
        if kind and inner.parts[0] != "small" and inner.stem != "model" and path.name != "scene.json":
            kept[f"./{name}/{inner.as_posix()}"] = data(path.read_bytes(), kind)
    return kept


def write(site, name, target):
    bundle = Bundle(Path(site), name)
    bundle.unit((Path(site) / name / "scene.js").resolve())
    bundle.unit((Path(site) / "code" / "page.js").resolve())
    code = "\n".join(["const units = {};", f"globalThis.packed = {json.dumps(pictures(Path(site), name))};", *bundle.text]).replace("</script", "<\\/script")
    look = "\n".join((Path(site) / "code" / f).read_text() for f in ("paper.css", "page.css")).replace('@import "./paper.css";', "")
    page = (Path(site) / "index.html").read_text()
    page = re.sub(r'<link rel="stylesheet"[^>]*>', lambda _: f"<style>{look}</style>", page)
    page = re.sub(r'\s*<link rel="preload"[^>]*>', "", page)
    page = re.sub(r"<script type=\"module\"[^>]*></script>", lambda _: f"<script>\n(() => {{\n{code}\n}})();\n</script>", page)
    target.write_text(page)
    return target.stat().st_size
