# Saltus

Short, adaptive brain training for NixOS. A *saltus* is a leap: how signals jump along a nerve, and
what logicians call a gap in an argument.

Press **Go** and you get one 90-second drill, chosen for you. Or run a session, a gauntlet, the
daily, or chase a PR.

![Golgi, the default theme](docs/train.png)

## Install (NixOS flake)

```nix
# inputs
saltus = {
    url = "github:mr-tinkle-winkle/saltus";
    inputs.nixpkgs.follows = "nixpkgs-unstable";
};

# modules
inputs.saltus.nixosModules.default
{
    services.saltus = {
        enable = true;
        user = "mrtw";
    };
}
```

Try it without installing: `nix run github:mr-tinkle-winkle/saltus`

## Drills

| Group | Drills |
|---|---|
| Vision | Field of view, object tracking |
| Memory | Dual n-back, complex span |
| Control | Rule switch, stop signal, color clash |
| Reasoning | Relational reasoning, does it follow?, name the flaw, hidden assumption, dropped point |
| Spatial | Mental rotation, paper folding |
| Precision | Time sense, pitch memory, rhythm memory, color memory |

Each one adjusts until you get about 80% right.

## Themes

![Themes](docs/themes.png)

Golgi (the default), Strip chart, Six pack, Crag, Iron, Dojo, Raked sand, Answer sheet, Halma, Op art, and Plain.
Each changes the layout, type, wording and movement, not just the colors, and each has a dark or light version.
They draw from your real data: branches thicken, plates grow, traces plot your history, and stones gather moss.

Drills look exactly the same in every theme, so scores stay comparable. Pick a theme, its version, and whether
things move in **Settings > Theme**.

## Sound

Every theme has its own set: droplets for Golgi, carabiners for Crag, plates for Iron, a lyre for Halma. Buttons, right
and wrong answers and PRs all have one, at the same loudness in every theme. **Settings > Sound** turns each kind off,
or keeps one set whatever the theme.

It plays through `pw-play`. If you hear nothing, run `saltus --sound-test`.

## Totals

**Progress > Total** combines related drills into one score: everything, one group, or the Gaming and Debating sets. It
starts at 100 and moves by how much harder your levels get, averaged over the drills in it, so trying something new never
lowers it. `saltus/totals.py` has the details.

## The IQ-style test

At the bottom of **Challenges**, for fun: 35 picture puzzles in 25 minutes, the format of Mensa Norway's online test with
original puzzles, new each time. The score comes from a standard test model, but the difficulties in it are judgements.
Nobody has been measured on these puzzles, so it shows a curve of where your IQ probably is rather than
one number. The curve also allows for picture puzzles being only part of what a full IQ test covers. Friends only see it if you
say so.

Afterwards you can go through every puzzle, with the right answer and the pattern. **Progress > IQ estimate** combines your
tests, challenges and drills into one guess that narrows as you do more. `saltus/estimate.py` says how, and what it can't know.

## Rest

Nine exercises: paced breathing, counting breaths, open sitting, body scan, tense and release, soft focus, an eye
break, five senses, and kind wishes. Optional brown noise, rain or a low drone. Nothing is scored and Go never
picks one. A one-minute cool-down is offered after sessions.

Only the time is kept, and it **stays private** unless you tick "Let friends see my Rest time".

## How it decides things

- **Go** picks something you're struggling with half the time, something you haven't done lately 30%
  of the time, and anything at all 20% of the time. Never the same drill twice in a row.
- **Struggling** = (30-day average - last 3 runs) / your usual variation, from 5 runs up.
- **Challenges** have fixed difficulty and PRs are kept per device, because a 500 Hz screen can flash
  for 2 ms and a 60 Hz one can't. Every timed run records the refresh rate it really got.
- **The transfer check** is four tasks you can't practice, taken monthly, to see whether you're
  getting better at the skill or only at the drill. It's one person's data: a hint, not proof.

## The reasoning drills

Every wording shows up in sound *and* flawed arguments, so recognizing the phrase doesn't give away
the answer. Each kind of flaw has at least 250 flawed and 200 sound wordings before the subject changes, and
the logic forms have thousands. The app never shows you the same text twice. Whether a formal
argument is valid is worked out by checking every possible case, not typed in by hand.

Single lines do come back eventually, always least-used first. The Progress page compares your
accuracy on new lines with ones you've met before, so you can see if you're learning the wording
instead of the logic.

![Name the flaw](docs/flaws.png)

## Friends

There's no server. Each person's app writes one file into a shared folder and Syncthing does the rest.

1. Make a folder and share it with your friends in Syncthing, set to send and receive.
2. In Settings, pick a name and choose that folder. Add a profile picture (a gif animates) and a one-line description if you like.

Your file is `<name>.<device>.json`, so two of your own computers never fight over one file; friends see
them combined under your name. Click anyone's card to see all their bests and latest scores. **Everything you do in Saltus is visible to anyone in that folder,
practice included.** The exception is Rest, which is left out unless you choose to share it.
Your picture goes beside it as `<name>.<device>.avatar.<ext>` (up to 12 MB).

## Your data

`~/.local/share/saltus/saltus.db`. Back up, export to a spreadsheet or import from Settings.

## Working on it

```
nix develop
python -m saltus
pytest                       # everything, a few minutes
python tools/shots.py out/ golgi crag:1     # screenshots of themes (name, or name:1 for its other version)
python tools/shots.py out/                  # screenshots of every drill
```

`HANDOFF.md` explains how it's put together.

The fonts in `saltus/fonts` are open source (SIL OFL or Apache 2.0); each license is next to them.
