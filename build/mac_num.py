"""Safari on an Intel Mac hands wrong numbers to Python: when exactly, and what helps?  mac_num.py WAY WAY ..  (each way a page of its own, for a few seconds)"""
import http.server, json, sys, threading, time, urllib.request
D = "http://127.0.0.1:4444"
PAGE = b"""<!doctype html><body><script type=module>
const way = location.pathname.slice(1), said = window.said = { way };
const quiet = ms => new Promise(r => setTimeout(r, ms));
// the smallest there can be: a function in wasm that gives back the number it is given
const raw = () => { const m = new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 6, 1, 96, 1, 124, 1, 124, 3, 2, 1, 0, 7, 5, 1, 1, 102, 0, 0, 10, 6, 1, 4, 0, 32, 0, 11]); return new WebAssembly.Instance(new WebAssembly.Module(m)).exports.f; };
async function small() {
  const f = raw(), vals = [0, 0.5, 7, -0.25, 1, 0.75, 123456.5, -3]; let n = 0, wrong = 0, first = ""; const t0 = performance.now();
  const one = way === "raw-ints" ? v => f(v | 0) : v => f(v);
  while (performance.now() - t0 < 8000) { for (let i = 0; i < 200000; i++) { const v = vals[i & 7], w = way === "raw-ints" ? v | 0 : v, g = one(v); n++; if (g !== w) { wrong++; first ||= n + ": " + w + " came as " + g; } } await quiet(0); }
  said.n = n; said.wrong = wrong; said.first = first; said.done = 1;
}
async function python() {
  const { loadPyodide } = await import("https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs"); const py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/" });
  const M = py._module, was = M.js2python_convertImmutable, whole = M._PyLong_FromDouble, broken = M._PyFloat_FromDouble;
  said.has = [whole, broken, M.__js2python_none, M.__js2python_true, M.__js2python_pyproxy].map(f => typeof f).join();
  if (way.startsWith("fix")) M.js2python_convertImmutable = v => { let r; if (typeof v === "number") r = Number.isSafeInteger(v) ? whole(v) : broken(v); else r = was(v); return r; };
  const only = way.startsWith("only-") ? way.slice(5) : "";
  let zero = 0; window.five = () => { const q = [zero, zero, 0, 0, 0]; return q; }; window.half = () => { const q = [zero + 0.5, zero - 0.25, 1, 0, 1]; return q; }; window.one = () => 7; window.part = () => 0.75; window.others = () => [undefined, true, false, "shell", 2 ** 40, zero ? 1 : 0, 1]; let back; window.keep = f => { back = f.copy(); }; window.give = () => back.copy();
  const turn = py.runPython(`
from js import five, half, one, part, others, keep, give
seen, n, only = {}, 0, "ONLY"
def look(kind, i, v, want):
    if type(v) not in (int, float) or v != want:
        k = "%s[%d] %r came as %s %.60r" % (kind, i, want, type(v).__name__, v); seen[k] = seen.get(k, 0) + 1
def go(kind, f):
    global n
    try: f()
    except Exception as e:
        k = kind + " " + type(e).__name__ + " " + str(e)[:90]; seen[k] = seen.get(k, 0) + 1
    n += 1
def a():
    for i, v in enumerate(five()): look("whole", i, v, 0)
def b():
    for i, v in enumerate(half()): look("broken", i, v, (0.5, -0.25, 1, 0, 1)[i])
def c(): look("one", 0, one(), 7)
def d(): look("part", 0, part(), 0.75)
want = (None, True, False, "shell", 2 ** 40, 0, 1)
def e():
    for i, v in enumerate(others()):
        if type(v) is not type(want[i]) or v != want[i]: look("other", i, v, "%r" % (want[i],))
def g():
    f = give()
    if f is not turn: look("function", 0, f, "itself")
jobs = [(k, f) for k, f in (("whole", a), ("broken", b), ("one", c), ("part", d), ("other", e), ("function", g)) if not only or k == only]
def turn(dt, i):
    for _ in range(150):
        for k, f in jobs: go(k, f)
    look("argument", 0, dt, 0.0166); look("argument", 1, i, 5)
    return "%d rounds, %d wrong: %s" % (n, sum(seen.values()), list(seen.items())[:7])
from pyodide.ffi import create_proxy
keep(create_proxy(turn, roundtrip=False))
turn`.replace("ONLY", only));
  const t0 = performance.now(); let k = 0; while (performance.now() - t0 < 9000) { try { said.py = turn(0.0166, 5); } catch (e) { said.failed = String(e).slice(-300); break; } if (!said.first && !/ 0 wrong/.test(said.py)) said.first = ((performance.now() - t0) / 1000).toFixed(1) + " s"; await quiet(0); }
  said.done = 1;
}
(way.startsWith("raw") ? small() : python()).catch(e => { said.failed = String(e); said.done = 1; });
</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(PAGE))); self.end_headers(); self.wfile.write(PAGE)
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8799), H).serve_forever, daemon=True).start()
if __name__ == "__main__" and sys.argv[1] == "serve": time.sleep(1e6)
def ask(path, body=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(D + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60))["value"]
s = "/session/" + ask("/session", {"capabilities": {"alwaysMatch": {"browserName": "safari"}}})["sessionId"]
for way in sys.argv[1:]:
    ask(s + "/url", {"url": "http://127.0.0.1:8799/" + way}); t0 = time.time(); said = None
    while time.time() - t0 < 40:
        time.sleep(1)
        try: said = ask(s + "/execute/sync", {"script": "return JSON.stringify(window.said || null)", "args": []})
        except Exception as e: said = str(e)
        if said and '"done"' in said: break
    print("WAY", said, flush=True)
urllib.request.urlopen(urllib.request.Request(D + s, method="DELETE"))
