"""Get a computer build's inputs ready from the published play page.

usage: python -B build/prepare.py WEBREPO OUT [windows|mac|linux]

WEBREPO is a checkout of the public play repo (Howzit5217/turtle-racing-web).  The game is taken as that page carries
it (compiled), less the browser's own stand-ins, with the app window's part from app/.  OUT gets game/, web/ (the
page itself, which the program shows in its own window, with app.json listing its files), the plain version number
in `version`, and the icons: turtle.ico and version.txt for Windows, turtle.iconset/ for a Mac, turtle.png for Linux.
Run it with the very Python the build packs: compiled parts are made for one version of Python, and it stops if they
are not this one's.
"""
import base64
import importlib.util
import io
import json
import os
import re
import shutil
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SHIMS = {"turtle.pyc", "webboot.pyc"}          # (the browser's stand-ins: a computer has Python's own turtle)
APP = os.path.join(HERE, os.pardir, "app")      # (the app window's part, which the page does not carry)
FILES = ("index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "version.json")


def ico(png_of, sizes=(16, 24, 32, 48, 64, 128, 256)):
    """A Windows icon file holding the badge at each size (PNG inside, as Windows has read since Vista)."""
    images = [png_of(n) for n in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    at = 6 + 16 * len(sizes)
    table = b""
    for n, data in zip(sizes, images):
        table += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), at)
        at += len(data)
    return head + table + b"".join(images)


VERSION = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=%(t)s, prodvers=%(t)s, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0,
                    date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
          StringStruct('FileDescription', 'Turtle Racing'),
          StringStruct('FileVersion', '%(v)s'),
          StringStruct('InternalName', 'TurtleRacing'),
          StringStruct('OriginalFilename', 'TurtleRacing.exe'),
          StringStruct('ProductName', 'Turtle Racing'),
          StringStruct('ProductVersion', '%(v)s')])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
"""

# a Mac's icon set: each picture's name, and its size in pixels
ICONSET = (("16x16", 16), ("16x16@2x", 32), ("32x32", 32), ("32x32@2x", 64), ("128x128", 128), ("128x128@2x", 256),
           ("256x256", 256), ("256x256@2x", 512), ("512x512", 512), ("512x512@2x", 1024))


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as h:
        h.write(data)


def compiled_for_this_python(name, data):
    if data[:4] != importlib.util.MAGIC_NUMBER:
        sys.exit("%s was compiled for another Python than %s" % (name, sys.version.split()[0]))
    return data


if __name__ == "__main__":
    web, out = sys.argv[1], sys.argv[2]
    kind = sys.argv[3] if len(sys.argv) > 3 else "windows"
    with open(os.path.join(web, "index.html"), encoding="utf-8") as h:
        page = h.read()
    packed = re.search(r'<script type="text/plain" id="game"[^>]*>(.*?)</script>', page, re.S)
    if not packed:
        sys.exit("no game in the play page")
    game = os.path.join(out, "game")
    shutil.rmtree(game, ignore_errors=True)
    n = 0
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(packed.group(1)))) as z:
        for name in z.namelist():
            if name in SHIMS or not name.endswith(".pyc"):
                continue
            put(os.path.join(game, *name.split("/")), compiled_for_this_python(name, z.read(name)))
            n += 1
    for base, dirs, names in os.walk(APP):
        for f in names:
            if f.endswith(".pyc"):
                rel = os.path.relpath(os.path.join(base, f), APP)
                with open(os.path.join(base, f), "rb") as h:
                    put(os.path.join(game, rel), compiled_for_this_python(rel, h.read()))
                n += 1
    sys.path.insert(0, game)
    from turtleracing import icon, update
    from desktop.shell import manifest
    v = update.VERSION
    with open(os.path.join(web, "version.json"), encoding="utf-8") as h:
        if json.load(h)["version"] != v:
            sys.exit("the play page's version.json does not match the game it carries (%s)" % v)
    with open(os.path.join(out, "version"), "w", encoding="utf-8", newline="") as h:
        h.write(v)
    # the page itself, for the program to show in its own window
    page_out = os.path.join(out, "web")
    shutil.rmtree(page_out, ignore_errors=True)
    os.makedirs(page_out)
    for f in FILES:
        shutil.copy2(os.path.join(web, f), os.path.join(page_out, f))
    shutil.copytree(os.path.join(web, "py"), os.path.join(page_out, "py"))
    if os.path.isdir(os.path.join(web, "sky")):     # (2.15.0: the pictures of what lies round each course)
        shutil.copytree(os.path.join(web, "sky"), os.path.join(page_out, "sky"))
    listed = manifest(page_out)
    if kind == "windows":
        put(os.path.join(out, "turtle.ico"), ico(icon.png))
        t = tuple(int(x) for x in v.split(".")) + (0,) * (4 - len(v.split(".")))
        with open(os.path.join(out, "version.txt"), "w", encoding="utf-8", newline="") as h:
            h.write(VERSION % {"v": v, "t": repr(t)})
    elif kind == "mac":
        made = {}
        for name, px in ICONSET:
            if px not in made:
                made[px] = icon.png(px)
            put(os.path.join(out, "turtle.iconset", "icon_%s.png" % name), made[px])
    else:
        put(os.path.join(out, "turtle.png"), icon.png(256))
    print("game: %d compiled parts; page: %d files, %d kB; icons for %s; version %s"
          % (n, len(listed["files"]), sum(s for s, _ in listed["files"].values()) // 1024, kind, v))
