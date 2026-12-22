# Handoff

Read this first if you're a new Claude picking Saltus up. State as of 2026-12-22: 0.6.4: clicking a friend's card opens their profile (bests, drill levels, latest 20); 0.6.3: file pickers are the system's own through the XDG portal like afterglow (SALTUS_NATIVE_DIALOGS=0 turns it off); 0.6.2 (the Nix build's tests have no Pillow: never import PIL in tests/test_core.py or test_argue.py): looping previews on every drill card (gui/demo.py: the real drill, a small player answering for it, captions for every sound, sound only on hover), Random theme on opening, profile pictures and descriptions for Friends (like afterglow's; gifs animate; descriptions one plain line, 160 characters). 0.5.1: field of view's blots fully cover the flash; 0.5.0: an overall IQ estimate, and going back over IQ test answers.

## What the owner asked for
- A training *tool*, not a game: no ranks, no unlocks. Desktop only, NixOS only. No VR.
- Mostly used at random for one or two drills; a planned session is about 15 minutes.
- Full themes rather than the plain kit look. He kept all ten concepts; Golgi is the default. The plain black and white
  look on his `qt_ui_kit` is still there as Plain (the kit is vendored in `saltus/qt_ui_kit`; its
  `UI_THEMING_GUIDE.md` lists bugs that were expensive to find, read it before UI work).
- Meditation and other relaxation, with sharing it optional (it's off by default, his choice).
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
| `rest.py`, `gui/sitter.py` | the Rest exercises, and the screen they run on |
| `gui/skin.py` | the theme engine: `Skin` is the base class, and documents every hook |
| `gui/skins_a.py`, `skins_b.py` | the ten themes |
| `gui/shell.py` | home: background, page list, the themed Train page, page transitions |
| `gui/stage.py` | runs drills: canvas, plans (Practice, Fixed, Check), cards, summary |
| `gui/pages.py`, `chart.py`, `parts.py`, `app.py` | the rest of the window |

**Adding a drill:** subclass `Drill`, implement `new_trial`, `step`, `draw` and input, add it to `TRAINING` in
`drills/__init__.py`, teach `act()` in `tests/test_drills.py` to play it. Settings, charts, challenges, Go and the
leaderboards pick it up from there.

**Adding a theme:** subclass `Skin`, give it two palettes, `nav`, `content`, `art`, `hots`, `paint_*`, and register it in
`all_skins()`. `tests/test_themes.py` then checks that nothing overlaps or runs off the window at three shapes, that text
has enough contrast, and that it draws with no history and with a lot.

## Rules that aren't obvious
- **Drills never follow the theme.** `drills/base.py` has its own fixed look; anything themed is drawn inside
  `with dressed(skin):`. A test renders drills under all 22 theme versions and expects identical pixels.
- Themes are drawn in a 1240 x 820 space; `Ext` is the spare room at the edges when the window has another shape.
- `ground()` is static and cached, `art()` depends on your data, and `under`/`over`/`paint_hot` run every frame.
- Three fonts have a Reserved Font Name (IM Fell, Cabin Sketch, Share Tech), so they ship unmodified. `tools/make_fonts.py`
  trims the others.
- Rest runs have mode `rest`. They're filtered out in `Friends.publish`, the only place that writes to the shared folder.
- **Level is always higher = harder.** `value(level)` converts to the natural unit for display.
- **Timing comes from `swapped()`**, not `paint()`: that's when a frame is really on screen. Phases start counting
  when they first become visible. A flash that a dropped frame stretched is redone and not counted.
- A key can change the phase between paint and swap; `_painted` guards against crediting the old frame.
- Trials use `rng_for(seed, index)`, so a daily is identical however fast you go. Dailies pass `store=None`
  to the bank, because the least-used-first choice depends on your history.
- Mixed (gauntlet) runs come out lower. They have their own chart line and are never used for struggle.
- `stop` measures stopping time (SSRT) over a run, so it has no per-trial level. `result()["level"]` may be None.
- After one drill the main button (Space, Enter) is Move on, which goes straight to the next pick. He asked for that.
- The window stays full screen between drills. Only Esc on the home screen or F11 leaves it.
- The rule switch drill always shows what left and right mean. It used to hide them from level 26, which he read as a bug.
- If a change makes a drill's challenge scores incomparable, raise its `rev`, which renames its sprint and climb. The
  gauntlet id is separate.
- **Reasoning text must make sense to anyone on first read.** He found "the stove is packed" and "the path is marked" harder to
  decode than the logic. Say plainly what is happening, avoid trade words, and name the subject in every `why` and `rebut`,
  because those are shown before or without the claim. `tests/test_argue.py` checks part of this.
- **Drill screens are soft on purpose** (`PLAIN`, `LIT`, `GOOD` in `drills/base.py`). Black and white left him with after-images that hid
  the next thing. By default the screen follows how light the theme is, and the stage cross-fades in and out. Don't put
  large areas of text colour on screen: use `lit()`.
- The stage photographs the canvas to cross-fade, and that paints it. It must happen while the drill still exists (`_leg_done`).
  0.3.2 and 0.3.3 got this wrong and ended every drill on a black screen; tests had animations off. Keep one test with them on.
- A new drill needs a player in gui/demo.py `plan()`, or its preview just sits there; the preview tests check every drill answers right and loops.
- Friend pictures are <name>.<device>.avatar.<ext> beside their file; only that exact name, a picture type and up to 12 MB is ever opened.
- Field of view's blots must be at least as bright as the dot, well over its size and on its exact spots, or he sees the after-image past them.
- Field of view has no decoys and its mask is the same gray blot everywhere: he took the old mask's shapes for answers.
- Totals are a chained index, not an average of levels (see the top of `totals.py`). When a drill's `rev` goes up, `cuts()` notes the
  time and that drill starts a new baseline from there.
- `estimate.py` is the overall IQ guess. Every number in `NORMS` is a judgement. Growth is compared with an expected learning curve, because
  practice doesn't raise IQ: don't let raw progress push the estimate up.
- IQ papers are rebuilt from the seed and `form`. Form 1 (0.4.0) must keep giving the same puzzles: changing `_fill`, `puzzle` or `FORM`
  breaks looking back at old attempts. Add a form 3 instead.
- `iq.py`: puzzles are checked to have one answer under every sensible reading, and options are balanced so they give nothing away.
  There are no norms, so never show the score without its curve (`draw_curve`). He asked for that. Change `KEY` if puzzles or scoring change.
- Whose turn it is and how it went are shown the same way everywhere (`Drill.cues`, `cue()`, `show()`, `draw_cue`): outlined
  label = just watch, filled label = your turn, then Right / Wrong / Too slow plus a coloured edge that fades. A new drill
  that moves on by itself needs `cues`. N-back holds each result for 0.6 s (`VERDICT`) and says when a match was missed.
- Stop signal: 8 arrows with no rings measure your own speed, then anything over 1.4x that counts as waiting. Losing to the ring is never shown as
  a mistake, because the staircase aims for half.
- Reasoning drills ignore answers in the first half second: a leftover double click used to answer the next question.
- **Don't use Qt's audio classes.** QSoundEffect was silent on his machine in 0.1-0.2, though it played in the sandbox through
  both PulseAudio and PipeWire 1.6.12. Jeeves and Afterglow use pw-play, so `saltus/mixer.py` does too: its own process
  (drawing can't make it stutter), one open stream, 20-30 ms from command to sound. It needs `--raw`.
- `sounds.cue(name)` is the only call the interface makes. Sets are in `sounds/ui/<theme>`, made and levelled by
  `tools/make_ui_sounds.py`. Pitch and rhythm play the same neutral sounds in every theme.
- If sound fails, `Sound.audible` goes False: n-back shows its letters, and Go stops picking the pitch drill.
- The GL canvas is created once with the window. Adding a GL widget later makes Qt rebuild the window.
- Friend files are untrusted input: `_clean_run` checks every field. They never touch the local database unless the
  player links a file as their own other computer.

## Checked, and not
- Checked: full test suite; every page and drill by screenshot; a real OpenGL window (software rendered); click
  timing and seamless loops from recorded audio; the package and the NixOS module *evaluate* against nixpkgs of 2026-12-16 with the
  exact block from his config; n-back, rhythm, pitch and Rest recorded through a real PipeWire 1.6.12, on X11 and headless Wayland (Weston);
  every button on every page pressed in every theme (Settings in Plain only).
- `saltus --sound-test` says a letter and reports what played it. Ask for its output if he has no sound.
- **Not checked:** an actual `nix build` (the binary cache wasn't reachable), and anything on his hardware: KDE, the
  500 Hz monitor, Syncthing between two machines. Drawing a frame costs about 0.3 ms of Python, so 500 Hz should
  fit, but look at "Flash, measured" after a field of view run.

## Ideas not started
- Difficulty numbers (`par`, deadlines, step sizes) are educated guesses. Tune them once there are real runs.
- Spoken debate drills; matching friends' dailies over time; a drill that mixes peripheral vision with a central task.
