"""Check that PyInstaller's launcher for this computer was compiled here, from PyInstaller's own source.

usage: python launcher_check.py WHEEL_DIR    (WHEEL_DIR holds the same PyInstaller as it comes ready-made, for comparison)

Every program packed with the ready-made PyInstaller starts from the very same launcher, malware's included, so virus
checkers learn to flag it; a launcher compiled here is the game's own.  Stops with an error if it is the shared one.
"""
import glob
import hashlib
import os
import sys
import zipfile

import PyInstaller

here = os.path.join(os.path.dirname(PyInstaller.__file__), "bootloader", PyInstaller.PLATFORM)
wheel = zipfile.ZipFile(glob.glob(os.path.join(sys.argv[1], "*.whl"))[0])
names = set(wheel.namelist())
seen = 0
for f in ("run", "runw", "run.exe", "runw.exe"):
    path, name = os.path.join(here, f), "PyInstaller/bootloader/%s/%s" % (PyInstaller.PLATFORM, f)
    if not os.path.exists(path) or name not in names:
        continue
    mine, theirs = open(path, "rb").read(), wheel.read(name)
    seen += 1
    print("%s/%s: compiled here %d bytes %s | the shared one %d bytes %s" % (
        PyInstaller.PLATFORM, f, len(mine), hashlib.sha256(mine).hexdigest()[:16], len(theirs),
        hashlib.sha256(theirs).hexdigest()[:16]))
    if mine == theirs:
        sys.exit("%s is the shared launcher: it was not compiled here" % f)
if not seen:
    sys.exit("no launcher found in " + here)
print("launchers compiled here:", seen)
