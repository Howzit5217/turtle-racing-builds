"""The released Mac program with the live page and a logger put into it: where does it stop?  mac_app.py PROGRAM PAGE_FOLDER SHOTS WAY WAY .."""
import http.server, json, os, shutil, subprocess, sys, threading, time
prog, folder, out, *ways = sys.argv[1:]; T0 = time.time()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        print("   %5.1f %s" % (time.time() - T0, self.rfile.read(int(self.headers["Content-Length"])).decode()[:600]), flush=True); self.send_response(204); self.send_header("Content-Length", "0"); self.end_headers()
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8799), H).serve_forever, daemon=True).start()
LOG = """<script>(() => { const S = sessionStorage, n = 1 + +(S.getItem("lk") || 0); S.setItem("lk", n); const say = window.__say = t => { try { navigator.sendBeacon("http://127.0.0.1:8799/", "[start " + n + ", " + Math.round(performance.now()) + " ms] " + t); } catch (e) { } };
say("page starts, app " + !!window.turtleRacingApp + ", " + navigator.userAgent.slice(-40)); const f = window.fetch; window.fetch = function (u, o) { const w = String(u && u.url || u).slice(-60); say("fetch " + w); return f.call(this, u, o).then(r => { say("  got " + w + " " + r.status); return r; }, e => { say("  failed " + w + " " + e); throw e; }); };
for (const k of ["compileStreaming", "instantiateStreaming", "compile", "instantiate"]) { const was = WebAssembly[k]; if (was) WebAssembly[k] = function (...a) { say(k); return was.apply(this, a).then(r => { say("  done " + k); return r; }, e => { say("  failed " + k + " " + e); throw e; }); }; }
for (const e of ["DOMContentLoaded", "readystatechange"]) document.addEventListener(e, () => say(e + " " + document.readyState)); window.addEventListener("load", () => say("load")); window.addEventListener("pagehide", () => say("pagehide"));
const c = console.error; console.error = (...a) => { say("error " + a.join(" ").slice(-300)); c.apply(console, a); }; window.addEventListener("error", e => say("error " + e.message)); window.addEventListener("unhandledrejection", e => say("rejection " + e.reason));
document.addEventListener("webglcontextlost", () => say("card let go"), true); let k = 0; const t = setInterval(() => { let w = "loading"; try { if (window.turtleRacing) w = turtleRacing.__builtins__.get("eval")("type(game.scene).__name__ + chr(32) + str(round(game.scene.t, 1))", turtleRacing.__dict__); } catch (e) { w = "no scene yet"; } say("still here: " + w); if (++k > 14) clearInterval(t); }, 6000); })();</script>"""
src = open(os.path.join(folder, "index.html"), encoding="utf-8").read()
def put(s, a, b): assert s.count(a) == 1, (a, s.count(a)); return s.replace(a, b)
page = src.replace("<head>", "<head>" + LOG, 1)
for a, b in (('const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");', '__say("before import");@__say("import done");'), ("const py = await loadPyodide({ indexURL: PYODIDE });", '@__say("Python up");'), ("const names = run.course_names();", 'window.turtleRacing = run;@'), ("await wordsIn;", '@__say("words in");'), ("playing = true;\nsoundWake();", '@__say("PLAYING");')): page = put(page, a, b.replace("@", a) if a.startswith("await") or a.startswith("playing") else b.replace("@", a))
# the graphics card listened to before anything is asked of it
fixed = put(page, 'canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); cardGone(); });', "")
fixed = put(fixed, "const flat = gl ? null :", 'let cardWent = false; if (gl) { const gone = () => { if (!cardWent) { cardWent = true; cardGone(); } }; canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); gone(); }); if (gl.isContextLost()) gone(); }\nconst flat = gl ? null :')
if ways[0] == "try": sys.exit(open(out, "w", encoding="utf-8").write(fixed) and 0)
for way in ways:
    print("==", way, flush=True); s = put(page, "const cardHopeless = ", "const cardHopeless = true || ") if way == "flat" else fixed if way.startswith("fixed") else page
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(s)
    env = dict(os.environ, TURTLE_RACING_PAGE=folder, TURTLE_RACING_NO_FETCH="1", HOME=os.path.join(out, "..", "home-" + way)); os.makedirs(env["HOME"], exist_ok=True); T0 = time.time()
    if way == "own-home": env["HOME"] = os.environ["HOME"]
    p = subprocess.Popen([prog], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); time.sleep(80); subprocess.run(["screencapture", "-x", os.path.join(out, way + ".png")]); p.terminate()
    try: print("   program said:", p.communicate(timeout=8)[0].decode()[-600:])
    except Exception as e: p.kill(); print("   ended by force")
