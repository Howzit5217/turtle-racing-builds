# Turtle Racing: computer builds

This repository packs the Turtle Racing web game into the Windows, Mac and Linux downloads. It holds no game code of
its own: each build takes the game, already compiled, from the published play page
([turtle-racing-web](https://github.com/Howzit5217/turtle-racing-web)), packs it with PyInstaller, tests it, and scans
it for viruses.

- Play in a browser: https://howzitstudio.com/turtleracing/
- Downloads: [the latest release](https://github.com/Howzit5217/turtle-racing/releases/latest)

| Folder | What it holds |
| --- | --- |
| `build/prepare.py` | takes the compiled game and the page out of the play repo, makes the icons and the version |
| `build/launch.py` | the program: the game in a window of its own, or the classic game |
| `build/selftest.py` | a test build that checks the game from inside |
| `build/launcher_check.py` | makes sure the program's launcher was compiled here, not the ready-made one |
| `app/` | the app window's part, compiled (the page does not carry it) |
| `.github/workflows/computers.yml` | the builds on GitHub's computers |
