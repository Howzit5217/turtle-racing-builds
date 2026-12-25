"""Safari (the engine of the Mac app's window too) on plain 3D drawing and on the game: mac_look.py SHOTS"""
import base64, http.server, json, os, subprocess, sys, threading, time, urllib.request
out = sys.argv[1]; D = "http://127.0.0.1:4444"
PLAIN = b"""<!doctype html><body style="margin:0;background:#fff"><canvas id=a width=300 height=200></canvas><canvas id=b width=300 height=200></canvas><canvas id=c width=300 height=200></canvas><canvas id=d width=300 height=200></canvas><p id=t></p><script>
function go(id, o, twice) { const c = document.getElementById(id), g = c.getContext("webgl", o); if (!g) return id + " none"; const s = (t, q) => { const h = g.createShader(t); g.shaderSource(h, q); g.compileShader(h); return h; }, p = g.createProgram(); g.attachShader(p, s(g.VERTEX_SHADER, "attribute vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }")); g.attachShader(p, s(g.FRAGMENT_SHADER, "precision mediump float; void main() { gl_FragColor = vec4(0., .6, .2, 1.); }")); g.linkProgram(p); g.useProgram(p); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-.8, -.8, .8, -.8, 0, .8]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
 const px = new Uint8Array(4); const f = () => { g.clearColor(.9, .1, .1, 1); g.clear(16640); g.drawArrays(4, 0, 3); g.readPixels(150, 100, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); if (twice) requestAnimationFrame(f); }; f(); return id + " middle " + [...px] + " error " + g.getError(); }
document.getElementById("t").textContent = [go("a", {}), go("b", { antialias: false }, 1), go("c", { alpha: false, antialias: true, stencil: true, depth: true }, 1), go("d", { alpha: false, antialias: false, stencil: true, depth: true }, 1)].join(" | ");
</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(PLAIN)
    def log_message(self, *a): pass
threading.Thread(target=http.server.HTTPServer(("127.0.0.1", 8799), H).serve_forever, daemon=True).start()
def ask(path, body=None):
    r = urllib.request.Request(D + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))["value"]
s = "/session/" + ask("/session", {"capabilities": {"alwaysMatch": {"browserName": "safari"}}})["sessionId"]
def js(t):
    try: return ask(s + "/execute/sync", {"script": t, "args": []})
    except Exception as e: return "failed " + str(getattr(e, "read", lambda: e)())[:300]
def shot(n):
    open(os.path.join(out, n + ".png"), "wb").write(base64.b64decode(ask(s + "/screenshot"))); subprocess.run(["screencapture", "-x", os.path.join(out, n + "-screen.png")])
ask(s + "/window/rect", {"width": 1000, "height": 700, "x": 0, "y": 30})
ask(s + "/url", {"url": "http://127.0.0.1:8799/"}); time.sleep(2); print("plain:", js("return document.getElementById('t').textContent")); shot("plain")
LOOK = """const q = {}; const t = (k, f) => { try { q[k] = f(); } catch (e) { q[k] = 'x ' + e; } };
t('playing', () => playing); t('card', () => cardName()); t('none', () => softwareCard()); t('error', () => gl.getError()); t('lost', () => gl.isContextLost()); t('size', () => [canvas.width, canvas.height, gl.drawingBufferWidth, gl.drawingBufferHeight, canvas.clientWidth, canvas.clientHeight]);
t('attrs', () => gl.getContextAttributes()); t('ext', () => gl.getSupportedExtensions().length); t('units', () => [gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS), gl.getParameter(gl.MAX_VERTEX_UNIFORM_VECTORS), gl.getParameter(gl.MAX_FRAGMENT_UNIFORM_VECTORS), gl.getParameter(gl.MAX_VARYING_VECTORS), gl.getParameter(gl.MAX_TEXTURE_SIZE)]);
t('program', () => { const p = gl.getParameter(gl.CURRENT_PROGRAM); return p && [gl.getProgramParameter(p, gl.LINK_STATUS), gl.getProgramInfoLog(p)]; }); t('text', () => document.body.innerText.slice(0, 300)); return JSON.stringify(q);"""
for name, tail in (("game", ""), ("nocard", "?paint=1")):
    ask(s + "/url", {"url": "https://howzitstudio.com/turtleracing/" + tail}); t0 = time.time()
    while time.time() - t0 < 60 and js("return typeof playing !== 'undefined' && playing") is not True: time.sleep(1)
    print(name, "plays after %.0f s" % (time.time() - t0)); js("window.__e = []; const w = console.error; console.error = (...a) => { __e.push(a.join(' ').slice(0, 300)); w.apply(console, a); }; window.addEventListener('error', e => __e.push(String(e.message))); window.__n = 0; (function f() { __n++; requestAnimationFrame(f); })()"); time.sleep(8)
    print(name, js(LOOK)); print(name, "pictures in 8 s:", js("return __n"), "errors:", js("return JSON.stringify(__e.slice(0, 5))")); shot(name)
    print(name, "drawn colors:", js("const c = document.createElement('canvas'); c.width = 64; c.height = 40; const x = c.getContext('2d'); x.drawImage(canvas, 0, 0, 64, 40); const d = x.getImageData(0, 0, 64, 40).data, m = {}; for (let i = 0; i < d.length; i += 4) { const k = d[i] + ',' + d[i + 1] + ',' + d[i + 2]; m[k] = (m[k] || 0) + 1; } return JSON.stringify(Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 6))"))
urllib.request.urlopen(urllib.request.Request(D + s, method="DELETE"))
