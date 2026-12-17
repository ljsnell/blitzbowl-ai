"""Build web/dist/: the browser page plus everything it needs from its own address.

    python web/build.py

The published artifact runs in a sandbox that lets a page download data only from its own
address and serves only some file types (not .zip or .py). So dist/ holds:

    index.html, worker.js         the page
    pyodide/                      the Pyodide runtime (downloaded once into web/.cache/)
    pyodide/stdlib.json           the standard-library modules the game imports, as text
                                  (listed in stdlib_files.txt); worker.js packs them into the
                                  archive Python expects
    app.json                      the game's own Python sources and data, as text

Serving the repository root locally (python -m http.server) needs none of this: the page
then loads Pyodide from its CDN and the sources from ../blitzbowl/.
"""
import json
import pathlib
import shutil
import urllib.request
import zipfile

VERSION = "0.27.7"
CDN = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
RUNTIME = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json"]

web = pathlib.Path(__file__).resolve().parent
root = web.parent
cache = web / ".cache" / VERSION
dist = web / "dist"


def cached(name):
    p = cache / name
    if not p.exists():
        cache.mkdir(parents=True, exist_ok=True)
        print("downloading", name)
        with urllib.request.urlopen(CDN + name) as r:
            p.write_bytes(r.read())
    return p


def main():
    if dist.exists():
        shutil.rmtree(dist)
    (dist / "pyodide").mkdir(parents=True)
    for f in RUNTIME:
        shutil.copy(cached(f), dist / "pyodide" / f)
    names = [l.strip() for l in (web / "stdlib_files.txt").read_text().splitlines()
             if l.strip() and not l.startswith("#")]
    z = zipfile.ZipFile(cached("python_stdlib.zip"))
    stdlib = {n: z.read(n).decode("utf-8") for n in names}
    (dist / "pyodide" / "stdlib.json").write_text(json.dumps(stdlib))
    pkg = root / "blitzbowl"
    app = {}
    for p in ["__init__.py", "engine.py", "ai.py", "play.py", "match.py", "data/boards.json", "data/teams.json", "data/deck.json"]:
        app[p] = (pkg / p).read_text(encoding="utf-8")
    (dist / "app.json").write_text(json.dumps(app))
    for f in ["index.html", "worker.js"]:
        shutil.copy(web / f, dist / f)
    files = sorted(p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file())
    size = sum((dist / f).stat().st_size for f in files)
    print(f"{len(files)} files, {size / 1e6:.1f} MB in {dist}")
    for f in files:
        print("  ", f)


if __name__ == "__main__":
    main()
