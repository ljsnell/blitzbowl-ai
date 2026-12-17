/* Runs the Python engine + AI in Pyodide, off the page's main thread.

The Pyodide runtime is loaded from ./pyodide/ beside this file when it is there (the published
artifact ships it, because its sandbox only lets a page download data from its own address);
otherwise from the CDN (fine when the page is served locally). web/build.py makes the
published folder, web/dist/. */
const CDN = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
let PYODIDE = new URL("pyodide/", self.location.href).href;
try {
  importScripts(PYODIDE + "pyodide.js");
} catch (e) {
  PYODIDE = CDN;
  importScripts(PYODIDE + "pyodide.js");
}

const FILES = ["__init__.py", "engine.py", "ai.py", "play.py", "match.py",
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
def watch_match(cfg, i):
    from blitzbowl.match import play_match
    from blitzbowl.play import game_state
    c = json.loads(cfg); i = int(i)
    board = c["boards"][i % len(c["boards"])]
    obs = None
    if c.get("animate"):
        from js import postMessage
        def obs(g, swap):
            st = game_state(g, flip=swap)
            st["log"] = st["log"][-14:]
            postMessage(json.dumps({"type": "frame", "i": i, "state": st}))
    nb = len(c["boards"])
    # which ends and who kicks off: balanced within every round of pitches, and over four rounds
    # each pitch sees all four combinations
    j = i + i // nb if nb > 1 else i
    r = play_match(board, c["a"], c["b"], j, c["seed"] + i, samples=c["samples"],
                   depth=(c["depth"], c["depth"]), log=True, observer=obs)
    st = game_state(r.pop("_game"), flip=r.pop("_swap"))
    r.pop("log", None)
    r["i"] = i
    r["board_name"] = st["board"]["name"]
    return json.dumps({"result": r, "state": st})
`;

let py = null;
let engineReady;                       // requests that arrive while Python is loading wait for it
const readyP = new Promise(r => { engineReady = r; });

let APP = null;   // the published build bundles the game's sources in app.json

async function fetchText(name) {
  if (APP === null) {
    try { const r = await fetch("app.json"); APP = r.ok ? await r.json() : {}; } catch (e) { APP = {}; }
  }
  if (name in APP) return APP[name];
  // a repository checkout served from its root: ../blitzbowl/...
  for (const base of ["../blitzbowl/", "blitzbowl/"]) {
    try {
      const r = await fetch(base + name);
      if (r.ok) return await r.text();
    } catch (e) { /* try next */ }
  }
  throw new Error("could not load " + name);
}

// ---- standard library: plain files packed into an uncompressed zip in memory
const CRC = new Uint32Array(256).map((_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
function crc32(b) {
  let c = 0xffffffff;
  for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function storedZip(files) {           // files: [[name, Uint8Array]]
  const enc = new TextEncoder(), parts = [], central = [];
  let off = 0;
  for (const [name, data] of files) {
    const n = enc.encode(name), crc = crc32(data);
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint32(14, crc, true);
    h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, n.length, true);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint32(16, crc, true);
    c.setUint32(20, data.length, true); c.setUint32(24, data.length, true); c.setUint16(28, n.length, true);
    c.setUint32(42, off, true);
    parts.push(h, n, data); central.push(c, n);
    off += 30 + n.length + data.length;
  }
  const size = central.reduce((t, x) => t + x.byteLength, 0);
  const e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true);
  e.setUint32(12, size, true); e.setUint32(16, off, true);
  return new Blob([...parts, ...central, e], { type: "application/octet-stream" });
}
async function localStdlib() {
  const r = await fetch(PYODIDE + "stdlib.json");
  if (!r.ok) throw new Error("could not load the Python standard library (" + r.status + ")");
  const enc = new TextEncoder();
  const files = Object.entries(await r.json()).map(([n, text]) => [n, enc.encode(text)]);
  return URL.createObjectURL(storedZip(files));
}

async function init() {
  post({ type: "progress", text: "Loading Python…" });
  const opts = { indexURL: PYODIDE };
  if (PYODIDE !== CDN) opts.stdLibURL = await localStdlib();
  py = await loadPyodide(opts);
  post({ type: "progress", text: "Loading the Blitz Bowl engine…" });
  py.FS.mkdirTree("/home/pyodide/blitzbowl/data");
  for (const f of FILES) {
    py.FS.writeFile("/home/pyodide/blitzbowl/" + f, await fetchText(f));
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  py.runPython(GLUE);
  engineReady();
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
    await readyP;
    let out;
    if (m.type === "new") out = call("new_game", JSON.stringify(m.cfg));
    else if (m.type === "answer") out = call("answer", m.i);
    else if (m.type === "setup") out = call("answer_setup", JSON.stringify(m.placement));
    else if (m.type === "undo") out = call("undo");
    else if (m.type === "load") out = call("load_game", m.text);
    else if (m.type === "watch") {
      return post(Object.assign({ type: "match", i: m.i }, JSON.parse(call("watch_match", JSON.stringify(m.cfg), m.i))));
    }
    else return;
    post({ type: "state", state: JSON.parse(out), save: call("save") });
  } catch (e) {
    post({ type: "error", text: String(e && e.message || e) });
  }
};
