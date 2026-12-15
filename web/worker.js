/* Runs the Python engine + AI in Pyodide, off the page's main thread. */
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
importScripts(PYODIDE + "pyodide.js");

const FILES = ["__init__.py", "engine.py", "ai.py", "play.py",
  "data/boards.json", "data/teams.json", "data/deck.json"];

const GLUE = `
import json
from blitzbowl.play import Session
from blitzbowl.engine import load_teams, load_boards
S = None
def meta():
    t = load_teams(); b = load_boards()
    return json.dumps({"teams": [{"key": k, "name": v.name, "source": v.source} for k, v in t.items()],
                       "boards": [{"key": k, "name": v.name} for k, v in b.items()]})
def new_game(cfg):
    global S
    S = Session(**json.loads(cfg)); return json.dumps(S.advance())
def answer(i):
    return json.dumps(S.answer(int(i)))
def answer_setup(placement):
    return json.dumps(S.answer_setup(json.loads(placement)))
def undo():
    return json.dumps(S.undo())
def load_game(text):
    global S
    S = Session.load(text); return json.dumps(S.advance())
def save():
    return S.save()
`;

let py = null;

async function fetchText(name) {
  // published artifact: ./blitzbowl/...; repo checkout served from its root: ../blitzbowl/...
  for (const base of ["blitzbowl/", "../blitzbowl/"]) {
    try {
      const r = await fetch(base + name);
      if (r.ok) return await r.text();
    } catch (e) { /* try next */ }
  }
  throw new Error("could not load " + name);
}

async function init() {
  post({ type: "progress", text: "Loading Python…" });
  py = await loadPyodide({ indexURL: PYODIDE });
  post({ type: "progress", text: "Loading the Blitz Bowl engine…" });
  py.FS.mkdirTree("/home/pyodide/blitzbowl/data");
  for (const f of FILES) {
    py.FS.writeFile("/home/pyodide/blitzbowl/" + f, await fetchText(f));
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  py.runPython(GLUE);
  post({ type: "ready", meta: JSON.parse(call("meta")) });
}

function call(fn, ...args) {
  return py.globals.get(fn)(...args);
}

function post(m) { self.postMessage(m); }

self.onmessage = async (ev) => {
  const m = ev.data;
  try {
    if (m.type === "init") return await init();
    let out;
    if (m.type === "new") out = call("new_game", JSON.stringify(m.cfg));
    else if (m.type === "answer") out = call("answer", m.i);
    else if (m.type === "setup") out = call("answer_setup", JSON.stringify(m.placement));
    else if (m.type === "undo") out = call("undo");
    else if (m.type === "load") out = call("load_game", m.text);
    else return;
    post({ type: "state", state: JSON.parse(out), save: call("save") });
  } catch (e) {
    post({ type: "error", text: String(e && e.message || e) });
  }
};
