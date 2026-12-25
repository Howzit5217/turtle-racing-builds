"""The released Mac program with the live page and a logger put into it: where does it stop?  mac_app.py PROGRAM PAGE_FOLDER SHOTS WAY WAY .."""
import http.server, json, os, shutil, socketserver, subprocess, sys, threading, time
prog, folder, out, *ways = sys.argv[1:]; T0 = time.time()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        print("   %5.1f %s" % (time.time() - T0, self.rfile.read(int(self.headers["Content-Length"])).decode()[:600]), flush=True); self.send_response(204); self.send_header("Content-Length", "0"); self.end_headers()
    def log_message(self, *a): pass
class Quick(http.server.ThreadingHTTPServer):           # (a name looked up here would be kept by the Mac and hide the program's own wait for it)
    def server_bind(self): socketserver.TCPServer.server_bind(self); self.server_name, self.server_port = self.server_address[:2]
threading.Thread(target=Quick(("127.0.0.1", 8799), H).serve_forever, daemon=True).start()
STATE = """def _state():
    sc = game.scene; ra = getattr(sc, "race", None); hu = getattr(ra, "human", None); out = [type(sc).__name__]
    for o, k in ((ra, "time"), (hu, "speed"), (hu, "s"), (hu, "laps_done"), (hu, "place"), (hu, "rank")):
        v = getattr(o, k, None)
        if isinstance(v, (int, float)): out.append("%s %.1f" % (k, v))
    out.append("song %s, songs found %d" % (game.song, sum(1 for k in game.save.stats if k.startswith("song:"))))
    return ", ".join(out)
"""
LOG = """<script>(() => { const __STATE = @STATE@; const S = sessionStorage, n = 1 + +(S.getItem("lk") || 0); S.setItem("lk", n); const say = window.__say = t => { try { navigator.sendBeacon("http://127.0.0.1:8799/", "[start " + n + ", " + Math.round(performance.now()) + " ms] " + t); } catch (e) { } };
say("page starts, app " + !!window.turtleRacingApp + ", " + navigator.userAgent.slice(-40)); const f = window.fetch; window.fetch = function (u, o) { const w = String(u && u.url || u).slice(-60); say("fetch " + w); return f.call(this, u, o).then(r => { say("  got " + w + " " + r.status); return r; }, e => { say("  failed " + w + " " + e); throw e; }); };
for (const k of ["compileStreaming", "instantiateStreaming", "compile", "instantiate"]) { const was = WebAssembly[k]; if (was) WebAssembly[k] = function (...a) { say(k); return was.apply(this, a).then(r => { say("  done " + k); return r; }, e => { say("  failed " + k + " " + e); throw e; }); }; }
for (const e of ["DOMContentLoaded", "readystatechange"]) document.addEventListener(e, () => say(e + " " + document.readyState)); window.addEventListener("load", () => say("load")); window.addEventListener("pagehide", () => say("pagehide"));
const c = console.error; console.error = (...a) => { say("error " + a.join(" ").slice(-300)); c.apply(console, a); }; window.addEventListener("error", e => say("error " + e.message)); window.addEventListener("unhandledrejection", e => say("rejection " + e.reason));
document.addEventListener("webglcontextlost", () => say("card let go"), true); const wait = ms => new Promise(r => setTimeout(r, ms)), key = async k => { for (const t of ["keydown", "keyup"]) { window.dispatchEvent(new KeyboardEvent(t, { key: k, code: k, bubbles: true })); await wait(90); } };
const state = () => { try { if (!window.__st) { turtleRacing.__builtins__.get("exec")(__STATE, turtleRacing.__dict__); window.__st = 1; } return turtleRacing.__dict__.get("_state")(); } catch (e) { return "no state: " + String(e).slice(-160); } };
window.__play = async () => { say("PLAYING"); await wait(5000); say("up: " + state()); for (let i = 0; i < 24 && !/^RaceScene/.test(state()); i++) { await key(i < 3 ? "Escape" : "Enter"); await wait(1100); if (i % 3 === 0) say("menus: " + state()); }
  for (let i = 0; i < 9; i++) { await wait(10000); let n = 0; const t = performance.now(); await new Promise(r => { const f = () => { n++; performance.now() - t < 1000 ? requestAnimationFrame(f) : r(); }; f(); }); say("race: " + state() + " | " + n + " pictures a second, " + (gl ? "card" : "flat canvas") + (/tripped/.test(document.body.innerText) ? " TRIPPED" : "")); } say("done"); }; })();</script>"""
src = open(os.path.join(folder, "index.html"), encoding="utf-8").read()
def put(s, a, b): assert s.count(a) == 1, (a, s.count(a)); return s.replace(a, b)
page = src.replace("<head>", "<head>" + LOG.replace("@STATE@", json.dumps(STATE)), 1)
for a, b in (('const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");', '__say("before import");@__say("import done");'), ("const py = await loadPyodide({ indexURL: PYODIDE });", '@__say("Python up");'), ("const names = run.course_names();", 'window.turtleRacing = run;@'), ("await wordsIn;", '@__say("words in");'), ("playing = true;\nsoundWake();", '@__play();')): page = put(page, a, b.replace("@", a) if a.startswith("await") or a.startswith("playing") else b.replace("@", a))
for way in ways:
    print("==", way, flush=True); s = put(page, "const cardHopeless = ", "const cardHopeless = true || ") if way == "flat" else page
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(s)
    env = dict(os.environ, TURTLE_RACING_PAGE=folder, TURTLE_RACING_NO_FETCH="1", HOME=os.path.join(out, "..", "home-" + way)); os.makedirs(env["HOME"], exist_ok=True); T0 = time.time()
    if way == "own-home": env["HOME"] = os.environ["HOME"]
    p = subprocess.Popen([prog], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); [(time.sleep(d), subprocess.run(["screencapture", "-x", os.path.join(out, way + "-%d.png" % n)])) for n, d in enumerate((20, 45, 55, 40))]; p.terminate()
    try: print("   program said:", p.communicate(timeout=8)[0].decode()[-600:])
    except Exception as e: p.kill(); print("   ended by force")
