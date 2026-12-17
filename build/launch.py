"""Turtle Racing for Windows, a Mac or Linux: the game as the browser plays it, in a window of its own (desktop/shell.py),
or with --classic (or where no such window can open) the game drawn by Python."""
import os
import sys

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "game"))

# The game's own parts come compiled in the "game" folder, where the packer cannot look: everything they use from
# Python itself is named here, so that it comes along.
import array
import bisect
import collections
import concurrent.futures
import concurrent.futures.process
import ctypes
import functools
import gc
import glob
import hashlib
import http.server
import json
import math
import multiprocessing
import multiprocessing.connection
import multiprocessing.queues
import multiprocessing.reduction
import multiprocessing.spawn
import multiprocessing.synchronize
import pickle
import random
import secrets
import select
import shutil
import socket
import ssl
import struct
import subprocess
import tarfile
import threading
import time
import tkinter
import tkinter.font
import tkinter.messagebox
import traceback
import turtle
import urllib.parse
import urllib.request
import webbrowser
import zlib
if sys.platform != "win32":
    import fcntl
    import multiprocessing.popen_spawn_posix
    import multiprocessing.resource_tracker
else:
    import multiprocessing.popen_spawn_win32


def _window_parts():
    """(Never run) the app window's parts, named here for the packer: WebView2 on Windows, WebKit on a Mac (a Linux
    computer goes without, to an app window of Chrome or Chromium, or the web browser)."""
    import webview
    import webview.platforms.winforms
    import webview.platforms.edgechromium
    import webview.platforms.cocoa


def window():
    """(2.10.2) The game as the browser plays it, drawn with the graphics card, in a window of its own (see
    desktop/shell.py); False if no window of any kind could be opened (or it went wrong): the classic game instead."""
    try:
        from desktop import shell
        return shell.run()
    except Exception:
        _note("app-crash.txt", traceback.format_exc())
        return False


def _note(name, text):
    from turtleracing.save import Save
    path = os.path.join(os.path.dirname(Save().path), name)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass
    return path


def play():
    from turtleracing.game import main
    try:
        main()
    except Exception:
        text = traceback.format_exc()
        path = _note("crash.txt", text)
        root = tkinter.Tk()
        root.withdraw()
        tkinter.messagebox.showerror("Turtle Racing", "The turtles tripped over something:\n\n%s\n\nDetails: %s"
                                     % (text.strip().splitlines()[-1], path))
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    # (2.10.0) a worker process (the game's textures worked out on the computer's other cores) starts as this program
    # too: it goes to its work here instead of opening another game; and the game is told it may start them
    multiprocessing.freeze_support()
    os.environ["TURTLE_RACING_POOL"] = "1"
    if "--classic" in sys.argv[1:] or not window():
        play()                                   # (the classic game, drawn by Python's turtles)
