"""A computer build, tested from inside: the same packing as launch.py, but it checks instead of playing.

Writes its report to the file named by TURTLE_RACING_REPORT.  With TURTLE_RACING_SHOTS (a folder) it also takes
pictures of a few screens, by the command in TURTLE_RACING_SHOT ("{}" for the picture's path).  With
TURTLE_RACING_UPDATE_FROM (a site holding version.json and the game) it updates itself from there, as a player would.
"""
import os
import sys

import launch                                    # (the same Python parts come along as in the real build)
import multiprocessing

multiprocessing.freeze_support()                 # ((2.10.0) a worker process started by the test below goes to its work)

out = []


def say(s):
    out.append(s)
    with open(os.environ["TURTLE_RACING_REPORT"], "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def shoot(g, name):
    """A picture of the screen, with the window on it."""
    folder, how = os.environ.get("TURTLE_RACING_SHOTS"), os.environ.get("TURTLE_RACING_SHOT")
    if not folder or not how:
        return
    import subprocess
    import time
    root = g.stage.root
    for _ in range(40):
        g.frame(1 / 60, events=[])
        root.update()
        time.sleep(0.02)
    path = os.path.join(folder, name + ".png")
    subprocess.run(how.replace("{}", path), shell=True, timeout=30)
    try:
        root.update()
        ps = os.path.join(folder, name + ".ps")
        g.stage.canvas.postscript(file=ps, colormode="color")     # (the canvas as drawn, whatever the screen shows)
    except Exception as e:
        say("postscript of %s failed: %r" % (name, e))


try:
    import importlib
    import platform
    import time
    import tkinter
    say("frozen: %s, %s %s, Python %s, Tk %s" % (bool(getattr(sys, "frozen", False)), sys.platform, platform.machine(),
                                                platform.python_version(), tkinter.Tcl().eval("info patchlevel")))
    root = os.path.join(launch.HERE, "game")
    names = []
    for here, dirs, files in os.walk(root):
        for f in files:
            if f.endswith(".pyc"):
                rel = os.path.relpath(os.path.join(here, f), root)[:-4].replace(os.sep, ".")
                names.append(rel[:-9] if rel.endswith(".__init__") else rel)
    bad = []
    for n in sorted(names):
        if n.split(".")[-1] in ("webstage", "webaudio", "webboot"):
            continue                              # (the browser's own: they need the page)
        try:
            importlib.import_module(n)
        except Exception as e:
            bad.append("%s: %r" % (n, e))
    say("imported %d modules, failed: %s" % (len(names), bad or "none"))

    # -- sound: the speaker, the band, and what comes out (not where a person might hear it) --------------------
    from turtleracing import audio, speakers
    from turtleracing.music import synthband
    mine = (speakers.AudioQueue,) if sys.platform == "darwin" else (speakers.Pulse, speakers.Alsa)
    for kind in () if os.environ.get("TURTLE_RACING_SILENT") else mine:
        try:
            sp = kind(audio.RATE, audio.BLOCK, 4)
            tone = [int(3000 * ((j // 25) % 2 * 2 - 1)) for j in range(audio.BLOCK)]
            wrote = sum(bool(sp.write(tone)) for _ in range(20))
            t0 = time.perf_counter()
            wrote += sum(bool(sp.write(tone)) for _ in range(129))     # (three seconds of sound, once it is full)
            took = time.perf_counter() - t0
            sp.close()
            say("speaker %s: opened, %d of 149 blocks taken; it played %.0f blocks a second (%d wanted)" % (
                kind.name, wrote, 129 / took, audio.RATE // audio.BLOCK))
        except Exception as e:
            say("speaker %s: %r" % (kind.name, e))
    try:
        if sys.platform != "darwin":
            raise OSError("not a Mac")
        syn = synthband.AppleSynth(audio.RATE)
        syn.midi(0xC0, 0, 0, 0)
        syn.midi(0x90, 60, 100, 10)
        got = []
        for _ in range(20):
            got += syn.render(audio.BLOCK) or []
        syn.midi(0x80, 60, 0, 0)
        say("Apple synth: rate x%d, %d samples, loudest %.0f" % (syn.every, len(got), max(abs(v) for v in got) if got else 0))
    except Exception as e:
        say("Apple synth: %r" % (e,))
    a = audio.Audio(enabled=not os.environ.get("TURTLE_RACING_SILENT"))
    peaks, cost, waits, gaps, last = [], [], [], [], [None]
    plain_block = a._block

    def measured():
        t0 = time.perf_counter()
        if last[0] is not None:
            gaps.append(t0 - last[0])
        last[0] = t0
        b = plain_block()
        cost.append(time.perf_counter() - t0)
        peaks.append(max(abs(v) for v in b))
        return b
    a._block = measured
    if a.out is not None:                         # (how long each block waits for the speaker to take it)
        plain_write = a.out.write

        def timed(data):
            t0 = time.perf_counter()
            took = plain_write(data)
            waits.append(time.perf_counter() - t0)
            return took
        a.out.write = timed
    say("sound: ok %s, speaker %s, band %s" % (a.ok, getattr(a.out, "name", None), type(a.band).__name__ if a.band else None))
    if a.ok:
        a.music("title")
        t0 = time.time()
        while time.time() - t0 < 6.0:
            time.sleep(0.25)
            if 2.0 < time.time() - t0 < 2.3:
                a.play("pick")
        loud = sorted(peaks)
        say("sound: %d blocks in 6 s (%.0f a second, %d wanted), loudest %d, middling %d, band at %.1f s, "
            "mixing %.1f ms a block (worst %.1f)" % (
                len(peaks), len(peaks) / 6.0, audio.RATE // audio.BLOCK, loud[-1] if loud else 0,
                loud[len(loud) // 2] if loud else 0, getattr(a.band, "pos", 0) / audio.RATE,
                1000 * sum(cost) / max(1, len(cost)), 1000 * max(cost or [0])))
        mean = lambda v: 1000 * sum(v) / max(1, len(v))
        say("sound: the speaker kept each block %.1f ms (worst %.1f); a block every %.1f ms (worst %.1f, %d over 30)" % (
            mean(waits), 1000 * max(waits or [0]), mean(gaps), 1000 * max(gaps or [0]), sum(g > 0.03 for g in gaps)))
        a.music(None)
    a.close()

    # -- a race, the settings, and screens ---------------------------------------------------------------------
    from turtleracing.game import Game
    from turtleracing import netplay, update, menus
    from turtleracing.lan import Lan, LOCAL
    from turtleracing.racescene import RaceScene
    from turtleracing.ai import Driver
    from turtleracing.util import Rng
    g = Game(quiet=True)
    g.go(RaceScene(g, 0, "race"))
    t0 = time.perf_counter()
    for i in range(900):
        g.frame(1 / 60, events=["ok"] if i % 30 == 0 else [])
        race = getattr(g.scene, "race", None)
        if race is not None and race.human is not None and race.human.driver is None:
            race.human.driver = Driver(race.human, "NORMAL", Rng(3), 0)
    race = g.scene.race
    say("race: %s, %.0f s of race in %.1f s, human at distance %.0f" % (race.track.name, race.time,
                                                                      time.perf_counter() - t0, race.human.dist))
    if os.environ.get("TURTLE_RACING_SHOTS"):
        g.stage.root.geometry("1280x720+0+0")
        g.stage.root.update()
        shoot(g, "race")
        g.back()
        g.go(menus.Help(g, menus.Help.COMPUTER))
        shoot(g, "help")
        g.back()
    o = menus.Options(g)
    g.go(o)
    for _ in range(5):
        g.frame(1 / 60, events=[])
    say("settings: %d rows in %d sections; auto detail %.2f, frame rate %d, version %s, fonts %s / %s" % (
        len(o.rows), len(o.parts), g.view.quality, g.frame_rate(), update.VERSION, g.stage.font, g.stage.mono))
    say("updates: frozen %s, kind %s, app %r, from %s" % (update.FROZEN, update.KIND, update.APP, update.GAME))
    say("rooms available: %s, local test mode: %s" % (netplay.available(), LOCAL))
    host, guest = Lan(), Lan()
    host.host("7777")
    t = time.time()
    while host.state() not in ("ready", "lost", "taken") and time.time() - t < 5:
        time.sleep(0.05)
    guest.join("7777")
    got = []
    t = time.time()
    while time.time() - t < 8 and len(got) < 3:
        for ev in host.take():
            got.append(("host", ev[0]))
            if ev[0] == "join":
                host.send('{"k":"hello"}', ev[1], False)
                host.send('{"k":"quick"}', ev[1], True)
        for ev in guest.take():
            got.append(("guest", ev[0], ev[2] if len(ev) > 2 else ""))
        time.sleep(0.02)
    say("room: host %s, guest %s, news %s" % (host.state(), guest.state(), got))
    host.close()
    guest.close()

    # -- (2.10.0) the worker processes that work out a course's textures on the computer's other cores ------------
    # (as the real program does from its first line: the race above was run before this was said, so the game's
    #  first try at them, without it, is forgotten first)
    os.environ["TURTLE_RACING_POOL"] = "1"
    from turtleracing import paving, tracks
    paving._POOL[:] = [None, False]
    tk = tracks.load(0)
    pv = paving.Paving(tk)
    pv.hi = True
    jobs = [j for j in (pv._road_args(tk.main, k) for k in range(0, tk.main.n, 20)) if j]
    ex = paving.pool()
    if ex is None:
        say("texture workers: none (%s cores)" % os.cpu_count())
    else:
        t0 = time.perf_counter()
        res = ex.submit(paving._work, [(rc.src, flat, corners, False, True, None) for rc, flat, corners in jobs]).result(timeout=180)
        same = 0
        for (rc, flat, corners), r in zip(jobs, res):
            here = paving._lay_piece(rc, flat, corners, 0, False, True)
            if (here is None and r is None) or (here and r and here[0].tobytes() == r[0] and
                                                here[1] == paving._unpack((None, r[0], r[1], None))[2]):
                same += 1
        say("texture workers: %d of them, %d of %d pieces the same, %.1f s" % (ex._max_workers, same, len(jobs), time.perf_counter() - t0))
        if same != len(jobs):
            raise RuntimeError("texture workers made different pieces")
        paving._stop_pool()

    # -- (2.10.2) the app window: the page inside this program, its little server, what it keeps -----------------
    import hashlib
    import json
    import urllib.error
    import urllib.request
    from desktop import shell
    c = shell.Copy.of(shell.BUNDLE)
    if c is None:
        raise RuntimeError("no page inside the program")
    bad = []
    for name, (size, sha) in c.files.items():
        with open(os.path.join(c.folder, *name.split("/")), "rb") as f:
            data = f.read()
        if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
            bad.append(name)
    say("app page: version %s (the game is %s), %d files, %d not as listed" % (c.version, update.VERSION, len(c.files), len(bad)))
    if bad or c.version != update.VERSION:
        raise RuntimeError("the page inside the program is not this version's")
    app = shell.App(shell._home())
    app.copy = app.newest()
    url = app.serve()
    page = urllib.request.urlopen(url, timeout=10).read()
    v = json.loads(urllib.request.urlopen(url + "version.json", timeout=10).read())["version"]
    w = urllib.request.urlopen(url + "py/pyodide.asm.wasm", timeout=10)
    wasm = (w.headers["Content-Type"], len(w.read()))
    ask = urllib.request.Request(url + "app/keep", data=json.dumps({"seq": 1, "k": "selftest", "v": "kept"}).encode(),
                                 headers={"X-Turtle-Racing": app.key, "Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(ask, timeout=10).read()
    with open(app.store.other, encoding="utf-8") as f:
        kept = json.load(f).get("selftest")
    try:
        urllib.request.urlopen(urllib.request.Request(url + "app/keep", data=b"{}", method="POST"), timeout=10)
        refused = False
    except urllib.error.HTTPError as e:
        refused = e.code == 403
    app.server.shutdown()
    say("app server: page %d bytes (told what it needs: %s), version %s, wasm %s %d bytes, kept %r, refused without "
        "its key: %s" % (len(page), b"window.turtleRacingApp=" in page[:4000], v, wasm[0], wasm[1], kept, refused))
    if not (b"window.turtleRacingApp=" in page[:4000] and v == c.version and wasm[0] == "application/wasm" and
            kept == "kept" and refused):
        raise RuntimeError("the app's server did not work")
    if sys.platform == "win32":
        import webview.platforms.winforms as wf
        say("app window: %s" % wf.renderer)
    elif sys.platform == "darwin":
        import webview.platforms.cocoa  # noqa: F401
        say("app window: WebKit")
    else:
        say("app window: %s" % (shell._chromium_exe() or "the web browser"))

    # -- an update, as a player would get it --------------------------------------------------------------------
    if os.environ.get("TURTLE_RACING_UPDATE_FROM"):
        update.check(soon=True)
        t = time.time()
        while update.ready() is None and time.time() - t < 15:
            time.sleep(0.1)
        say("update: site has %r (this is %s)" % (update.ready(), update.VERSION))
        update.go()
        t = time.time()
        while update.state()[0] == "get" and time.time() - t < 120:
            time.sleep(0.2)
        say("update: %s" % (update.state(),))
    g.stage.root.destroy()
    say("OK")
except Exception:
    import traceback
    say("FAILED\n" + traceback.format_exc())
