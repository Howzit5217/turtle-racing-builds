"""Safari (the engine of the Mac app's window too): does this Mac show 3D drawing at all, and what does the game really draw?  mac_look.py SHOTS PAGE_FOLDER
The game's picture is read out of the card's own memory, so it can be seen on a Mac that shows no 3D picture on its screen."""
import base64, http.server, json, os, struct, subprocess, sys, threading, time, urllib.request, zlib
out, folder = sys.argv[1:3]; D = "http://127.0.0.1:4444"
TEXT = b"<!doctype html><body style='background:#fff;font:40px sans-serif'><p>Only words, no canvas</p><div style='width:300px;height:200px;background:#c22'></div>"
FLAT = b"<!doctype html><body style='background:#fff;font:40px sans-serif'><p>A flat canvas</p><canvas id=a width=300 height=200></canvas><script>const x = document.getElementById('a').getContext('2d'); x.fillStyle = '#c22'; x.fillRect(0, 0, 300, 200);</script>"
CARD = b"<!doctype html><body style='background:#fff;font:40px sans-serif'><p>A 3D canvas</p><canvas id=a width=300 height=200></canvas><p id=t></p><script>const g = document.getElementById('a').getContext('webgl', { preserveDrawingBuffer: true }); g.clearColor(.8, .1, .1, 1); g.clear(16384); const px = new Uint8Array(4); g.readPixels(9, 9, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); let s; try { const c = document.createElement('canvas'); c.width = c.height = 4; const x = c.getContext('2d'); x.drawImage(g.canvas, 0, 0, 4, 4); s = [...x.getImageData(1, 1, 1, 1).data].join(); } catch (e) { s = String(e); } document.getElementById('t').textContent = 'in its memory ' + px.join() + ', copied to a flat canvas ' + s;</script>"
# only numbers handed from the page to Python, over and over, without the game: does one ever arrive as something else?
PY = b"""<!doctype html><body><pre id=t>loading</pre><script type=module>
const { loadPyodide } = await import("https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs"); const py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/" });
let a = 0, b = 0, extra = []; window.five = () => { const q = [a, b, 0, 0, 0, ...extra]; extra = []; return q; }; window.half = () => { const q = [a + 0.5, b - 0.25, 1, 0, 1]; return q; }; window.one = () => 7; window.part = () => 0.75;
const turn = py.runPython(`
from js import five, half, one, part
from pyodide.ffi import JsProxy
seen, n = {}, 0
def look(kind, i, v):
    if isinstance(v, JsProxy):
        k = (kind, i, v.typeof, str(v)); seen[k] = seen.get(k, 0) + 1
def turn(dt):
    global n
    look("argument", 0, dt)
    for _ in range(400):
        for i, v in enumerate(five()): look("whole", i, v)
        for i, v in enumerate(half()): look("broken", i, v)
        look("one", 0, one()); look("part", 0, part()); n += 12
    return "%d numbers handed over, %d wrong: %s" % (n, sum(seen.values()), seen)
turn`);
const t0 = performance.now(); let last = t0; function f(now) { try { window.said = turn((now - last) / 1000); } catch (e) { window.said = "FAILED " + e; return; } last = now; if (now - t0 < 30000) requestAnimationFrame(f); else window.done = 1; } requestAnimationFrame(f);
</script>"""
WATCH = """import turtleracing.webstage as w, pyodide.ffi as ffi
seen, frames = {}, 0
def watched(was):
    def take():
        global frames
        frames += 1; out = []
        for i, v in enumerate(was()):
            if isinstance(v, ffi.JsProxy):
                k = (i, v.typeof, str(v)[:80]); seen[k] = seen.get(k, 0) + 1; v = 0
            out.append(v)
        return out
    return take
w.takePointer = watched(w.takePointer); w.takeTouch = watched(w.takeTouch)
"""
page = open(os.path.join(folder, "index.html"), encoding="utf-8").read()
hook = [l for l in page.split("\n") if l.startswith("const run = py.runPython(")]; assert len(hook) == 1
page = page.replace(hook[0], hook[0] + "\nwindow.turtleRacing = run;", 1).replace("<head>", """<head><script>(() => { const was = HTMLCanvasElement.prototype.getContext; const S = sessionStorage; let lost = +(S.getItem("lookLost") || 0); S.setItem("lookLoads", +(S.getItem("lookLoads") || 0) + 1); const none = lost > 1 || /none=1/.test(location.search); HTMLCanvasElement.prototype.getContext = function (k, o) { if (k !== "webgl") return was.call(this, k, o); if (none) return null; if (this.isConnected) this.addEventListener("webglcontextlost", () => S.setItem("lookLost", ++lost)); return was.call(this, k, { ...o, preserveDrawingBuffer: true }); }; window.__e = JSON.parse(S.getItem("lookErrs") || "[]"); const w = console.error; console.error = (...a) => { __e.push("(start " + S.getItem("lookLoads") + ", " + Math.round(performance.now() / 1000) + " s) " + a.join(" ").slice(-700)); S.setItem("lookErrs", JSON.stringify(__e)); w.apply(console, a); }; window.addEventListener("error", e => __e.push(String(e.message))); window.addEventListener("unhandledrejection", e => __e.push("promise " + e.reason)); })();</script>""", 1).encode()
# the same page with every number handed to Python the way that is right in Safari 27.2 too (WebKit's bug 329421)
RIGHT = """ { const M = py._module, was = M.js2python_convertImmutable, whole = M._PyLong_FromDouble, broken = M._PyFloat_FromDouble; M.js2python_convertImmutable = v => { let r; if (typeof v === "number") r = Number.isSafeInteger(v) ? whole(v) : broken(v); else r = was(v); return r; }; }"""
import re
right, n = re.subn(rb"(py = await loadPyodide\(\{ indexURL: [\w.]+ \}\);)", lambda m: m.group(1) + RIGHT.encode(), page); assert n == 2, n
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".wasm": "application/wasm", ".webp": "image/webp"}
    def __init__(self, *a): super().__init__(*a, directory=folder)
    def do_GET(self):
        own = {"/text": TEXT, "/flat": FLAT, "/card": CARD, "/py": PY, "/": right if "right=1" in self.path else page}.get(self.path.split("?")[0])
        if own is None: return super().do_GET()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(own))); self.end_headers(); self.wfile.write(own)
    def log_message(self, *a): pass
    def handle(self):
        try: super().handle()
        except (BrokenPipeError, ConnectionResetError): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8799), H).serve_forever, daemon=True).start()
def ask(path, body=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(D + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=90))["value"]
s = "/session/" + ask("/session", {"capabilities": {"alwaysMatch": {"browserName": "safari"}}})["sessionId"]
def js(t):
    try: return ask(s + "/execute/sync", {"script": t, "args": []})
    except Exception as e: return "failed " + str(getattr(e, "read", lambda: e)())[:300]
def go(u): ask(s + "/url", {"url": "http://127.0.0.1:8799/" + u})
def screen(n): subprocess.run(["screencapture", "-x", os.path.join(out, n + ".png")])
def png(path, w, h, rgb):
    k = lambda t, d: struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + k(b"IHDR", struct.pack("!2I5B", w, h, 8, 2, 0, 0, 0)) + k(b"IDAT", zlib.compress(b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h)))) + k(b"IEND", b""))
READ = """const w = canvas.width, h = canvas.height; let d; if (gl) { d = new Uint8Array(w * h * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); } else d = flat.getImageData(0, 0, w, h).data; let t = null; try { t = ink.getImageData(0, 0, wordCanvas.width, wordCanvas.height); } catch (e) { }
const n = 2, W2 = Math.floor(w / n), H2 = Math.floor(h / n); let s = ""; for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) { const i = ((gl ? h - 1 - y * n : y * n) * w + x * n) * 4; let r = d[i], g = d[i + 1], b = d[i + 2]; if (t) { const j = (Math.floor(y * n * t.height / h) * t.width + Math.floor(x * n * t.width / w)) * 4, a = t.data[j + 3] / 255; r = r * (1 - a) + t.data[j] * a; g = g * (1 - a) + t.data[j + 1] * a; b = b * (1 - a) + t.data[j + 2] * a; } s += String.fromCharCode(r, g, b); } return [W2, H2, btoa(s), gl ? gl.getError() : "none, a flat canvas"];"""
STATE = """import json as _j
def _state():
    sc = game.scene; out = [type(sc).__name__]
    for o, k in ((sc, "t"), (getattr(sc, "race", None), "time"), (getattr(sc, "race", None), "clock"), (getattr(sc, "race", None), "t"), (getattr(getattr(sc, "race", None), "human", None), "speed"), (getattr(getattr(sc, "race", None), "human", None), "s"), (getattr(getattr(sc, "race", None), "human", None), "lap")):
        v = getattr(o, k, None)
        if isinstance(v, (int, float)): out.append("%s %.2f" % (k, v))
    return ", ".join(out)
"""
def state(n):
    print(n, "::", js("try { if (!window.__st) { turtleRacing.__builtins__.get('exec')(%s, turtleRacing.__dict__); window.__st = 1; } return Math.round(performance.now() / 1000) + ' s after the start: ' + turtleRacing.__dict__.get('_state')(); } catch (e) { return String(e).slice(-200); }" % json.dumps(STATE)), flush=True)
def memory(n):
    state(n)
    q = js(READ)
    if not isinstance(q, list): return
    raw = base64.b64decode(q[2]); png(os.path.join(out, n + ".png"), q[0], q[1], raw); print(n, q[0], "x", q[1], "different colors", len({raw[i:i + 3] for i in range(0, len(raw), 3)}), "error", q[3], "started", js("return sessionStorage.getItem('lookLoads')"), "scene", js("try { return turtleRacing.__builtins__.get('eval')('type(game.scene).__name__ + str([round(float(getattr(getattr(game.scene, k, None), chr(116), 0) or getattr(game.scene, k, 0) or 0), 2) for k in (chr(116), chr(99) + chr(108) + chr(111) + chr(99) + chr(107))])', turtleRacing.__dict__); } catch (e) { return String(e); }"), flush=True)
ask(s + "/window/rect", {"width": 1000, "height": 700, "x": 0, "y": 30})
for n in ("text", "flat", "card"): go(n); time.sleep(3); screen("0-" + n)
print("a plain 3D canvas:", js("return document.getElementById('t').textContent"), flush=True)
def tempo():
    js("window.__n = 0; const f = () => { __n++; requestAnimationFrame(f); }; f();"); time.sleep(3); return js("return __n")
def play(tail, name, keys, watch=False, race=8):
    go(tail); t0 = time.time()
    while time.time() - t0 < 60 and js("return typeof playing !== 'undefined' && playing") is not True: time.sleep(1)
    print(name, "plays after %.0f s," % (time.time() - t0), js("return (gl ? cardName() + (gl.isContextLost() ? ' (lost)' : '') : 'a flat canvas') + ', started ' + sessionStorage.getItem('lookLoads') + ' times, let go ' + (sessionStorage.getItem('lookLost') || 0)")); time.sleep(1)
    if watch: print(js("try { turtleRacing.__builtins__.get('exec')(%s, turtleRacing.__dict__); return 'watching'; } catch (e) { return String(e); }" % json.dumps(WATCH)))
    time.sleep(4); memory(name + "-1"); screen(name + "-on-screen")
    for i in range(keys):
        js("const k = '%s'; window.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: k, bubbles: true })); setTimeout(() => window.dispatchEvent(new KeyboardEvent('keyup', { key: k, code: k, bubbles: true })), 90);" % ("Escape" if i < 3 else "Enter")); time.sleep(1.6)
        if i in (4, 13): memory("%s-%d" % (name, i + 2))
    for i in range(race // 10 or 2): time.sleep(10 if race > 9 else 4); memory("%s-race%d" % (name, i))
    print(name, "errors:", js("return __e.slice(0, 9).join(' || ')"), "| tripped:", js("const m = document.body.innerText.match(/The turtles tripped[^]{0,3000}/); return m && m[0]"), "| pictures in 3 s:", tempo(), flush=True)
play("?right=1", "right", 16, race=90)
js("sessionStorage.clear()")
play("?a=1", "as-it-is", 16, race=30)
urllib.request.urlopen(urllib.request.Request(D + s, method="DELETE"))
