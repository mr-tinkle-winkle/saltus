# Handoff

Read this first if you're a new Claude picking Saltus up. State as of 2026-12-16: first version.

## What the owner asked for
- A training *tool*, not a game: no ranks, no unlocks. Desktop only, NixOS only. No VR.
- Mostly used at random for one or two drills; a planned session is about 15 minutes.
- Black and white, text icons, on his `qt_ui_kit` (vendored in `saltus/qt_ui_kit`; its
  `UI_THEMING_GUIDE.md` lists bugs that were expensive to find, read it before UI work).
- He doesn't want mental math drills.
- Debate drills are only worth having if people can't learn the phrases instead of the logic. He asked
  for 200-250 wordings per item and no repeats. `tests/test_argue.py` enforces both.
- Friend leaderboards through a Syncthing folder *he* sets up; friends see everything; best score per person,
  with the device shown.

## Map
| File | What |
|---|---|
| `store.py` | SQLite: runs, levels, settings, phrasing memory |
| `training.py` | staircase, struggle, Go's picker, seeds, scoring. No Qt |
| `challenges.py` | fixed challenges and the daily. **Never edit one in place**: change the id too |
| `friends.py` | the shared folder |
| `argue/` | `scenes`, `frames`, `topics`, `flaws` are text; `bank.py` assembles and proves |
| `drills/base.py` | what every drill shares; start here |
| `drills/*.py` | the drills; `check.py` is the transfer check |
| `gui/stage.py` | runs drills: canvas, plans (Practice, Fixed, Check), cards, summary |
| `gui/pages.py`, `chart.py`, `parts.py`, `app.py` | the rest of the window |

**Adding a drill:** subclass `Drill`, implement `new_trial`, `step`, `draw` and input, add it to `TRAINING` in
`drills/__init__.py`, teach `act()` in `tests/test_drills.py` to play it. Settings, charts, challenges, Go and the
leaderboards pick it up from there.

## Rules that aren't obvious
- **Level is always higher = harder.** `value(level)` converts to the natural unit for display.
- **Timing comes from `swapped()`**, not `paint()`: that's when a frame is really on screen. Phases start counting
  when they first become visible. A flash that a dropped frame stretched is redone and not counted.
- A key can change the phase between paint and swap; `_painted` guards against crediting the old frame.
- Trials use `rng_for(seed, index)`, so a daily is identical however fast you go. Dailies pass `store=None`
  to the bank, because the least-used-first choice depends on your history.
- Mixed (gauntlet) runs come out lower. They have their own chart line and are never used for struggle.
- `stop` measures stopping time (SSRT) over a run, so it has no per-trial level. `result()["level"]` may be None.
- Sounds end with 0.12 s of silence: Qt held the last few ms back and played them as a tick before the next clip.
- The GL canvas is created once with the window. Adding a GL widget later makes Qt rebuild the window.
- Friend files are untrusted input: `_clean_run` checks every field. They never touch the local database unless the
  player links a file as their own other computer.

## Checked, and not
- Checked: full test suite; every page and drill by screenshot; a real OpenGL window (software rendered); click
  timing from recorded audio; the package and the NixOS module *evaluate* against nixpkgs of 2026-12-16 with the
  exact block from his config.
- **Not checked:** an actual `nix build` (the binary cache wasn't reachable), and anything on real hardware: Wayland, the
  500 Hz monitor, Syncthing between two machines. Drawing a frame costs about 0.3 ms of Python, so 500 Hz should
  fit, but look at "Flash, measured" after a field of view run.

## Planned next
- **Themes** (2026-12-16): he wants full themes, not the plain kit look. Layout, icons, wording and animation all change,
  not just colors. Ten concepts are on a board called "Saltus theme concepts"; he picks before anything is built. Drills
  themselves must look and time the same in every theme, or scores stop being comparable.
- **Meditation and mental relaxation** (2026-12-16): he asked for meditation and maybe other kinds. Nothing is designed
  yet. Suggestions to put to him, none agreed: breath pacing, breath counting (lose count, start over), open
  monitoring with a soft bell, body scan, a quiet sound or visual focus, and a one-minute cool-down after a session.
  Suggested rules: no scores, PRs or leaderboards, and Go never picks it. Time sat could go on the Progress page.
  Ask whether it should sync to friends: everything else does.

## Ideas not started
- Difficulty numbers (`par`, deadlines, step sizes) are educated guesses. Tune them once there are real runs.
- Spoken debate drills; matching friends' dailies over time; a drill that mixes peripheral vision with a central task.
