"""The Rest exercises: what to show and when.  No Qt, no scores.

Nothing here is measured.  The only thing kept is how long you sat, and that stays on this computer
unless you choose to share it."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Moment:
    """What's on screen at one instant."""
    big: str = ""
    small: str = ""
    fill: "float | None" = None         # the breathing figure, 0 empty to 1 full; None = leave it resting
    step: int = 0                       # changes when a new step begins (that's when the soft chime plays)
    chime: bool = True


@dataclass
class Exercise:
    id: str
    name: str
    blurb: str
    how: list
    kind: str
    minutes: tuple = (1, 3, 5, 10, 20)
    usual: int = 5
    steps: list = field(default_factory=list)
    note: str = ""


def smooth(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


BREATHS = {
    "steady": ("Steady, 5.5 in and 5.5 out", [("Breathe in", 5.5, 0, 1), ("Breathe out", 5.5, 1, 0)]),
    "long": ("Long out-breath, 4 in and 6 out", [("Breathe in", 4, 0, 1), ("Breathe out", 6, 1, 0)]),
    "box": ("Box, 4 each side", [("Breathe in", 4, 0, 1), ("Hold", 4, 1, 1), ("Breathe out", 4, 1, 0), ("Rest", 4, 0, 0)]),
    "478": ("4-7-8", [("Breathe in", 4, 0, 1), ("Hold", 7, 1, 1), ("Breathe out", 8, 1, 0)]),
}

BODY = ["Feel your feet against the floor.", "Move up to your ankles and calves.", "Your knees, and the backs of your legs.", "Your hips, and the weight of you in the chair.",
        "Your lower back. Let it be held up.", "Your stomach, rising and falling.", "Your chest and ribs.", "Your hands. Each finger.", "Your forearms and elbows.",
        "Your shoulders. Let them drop.", "Your neck and throat.", "Your jaw. Let your teeth part.", "Your eyes, and the skin around them.", "Your forehead, and the top of your head.",
        "All of it at once, breathing."]
MUSCLES = [("fists", "Make fists.", "Open your hands."), ("arms", "Bend your elbows and tighten your arms.", "Let them fall."), ("shoulders", "Lift your shoulders to your ears.", "Drop them."),
           ("face", "Scrunch up your whole face.", "Let it go smooth."), ("jaw", "Press your lips together.", "Let your jaw hang."), ("stomach", "Tighten your stomach.", "Let it soften."),
           ("legs", "Straighten your legs and tighten them.", "Let them go heavy."), ("feet", "Curl your toes.", "Uncurl them.")]
EYES = [("Look at the farthest thing you can see.", 20), ("Blink slowly, ten times.", 12), ("Close your eyes. Cover them with your palms.", 20), ("Eyes open. Slowly look left, then right.", 10),
        ("Now up, then down.", 10), ("Back to something far away.", 20)]
SENSES = ["Find five things you can see.", "Four things you can feel.", "Three things you can hear.", "Two things you can smell.", "One thing you can taste.", "Take one slow breath."]
WISHES = [("For yourself.", ["May I be well.", "May I be at ease.", "May I be kind to myself."]), ("For someone who's good to you.", ["May you be well.", "May you be at ease.", "May you be happy."]),
          ("For someone you barely know.", ["May you be well.", "May you be at ease.", "May you be safe."]), ("For someone you find difficult.", ["May you be well.", "May you be at ease.", "May you be free of what troubles you."]),
          ("For everyone, everywhere.", ["May we be well.", "May we be at ease.", "May we look after each other."])]

EXERCISES = [
    Exercise("breathe", "Paced breathing", "Follow a shape that fills and empties.", ["Breathe in as the shape grows, and out as it shrinks.", "Breathe gently. Filling up all the way isn't the point."], "breath",
             note="If you feel lightheaded, stop and breathe normally. Skip the patterns with holds if you're pregnant or have a heart or breathing condition."),
    Exercise("count", "Counting breaths", "Count ten breaths, then start again. That's all of it.", ["Press Space on each out-breath, from one to nine.", "On the tenth, press Enter instead.",
             "You'll lose count. Everyone does. Noticing is the exercise."], "count"),
    Exercise("open", "Open sitting", "Sit, and let whatever turns up come and go.", ["Sit comfortably. Let your eyes close or rest low.", "When you notice you're lost in thought, that's the moment. Come back.",
             "A bell marks the start, the end, and now and then in between."], "bell", (3, 5, 10, 15, 20, 30), 10),
    Exercise("scan", "Body scan", "Move your attention slowly from your feet to your head.", ["Put your attention where the words say, and just notice what's there.", "You don't need to change anything.",
             "A soft chime marks each move, so you can keep your eyes closed once you know the order."], "steps", (3, 5, 10, 15, 20), 10, BODY),
    Exercise("release", "Tense and release", "Tighten one muscle group, then let it go.", ["Tighten gently for a few seconds, then let go all at once.", "Pay attention to the difference."], "muscle", (3, 5, 8), 5,
             note="Leave out anything that's injured or sore."),
    Exercise("drift", "Soft focus", "Rest your eyes on something slow.", ["Let your eyes rest on the shape without holding them there.", "Nothing to do and nothing to follow."], "drift"),
    Exercise("eyes", "Eye break", "Give your eyes a rest from the screen.", ["Look away from the screen when it says to.", "A chime tells you when to change, so you don't need to look back."], "eyes", (2, 3, 5), 2),
    Exercise("senses", "Five senses", "Come back to the room you're in.", ["Find each thing slowly. There's no wrong answer.", "Press Space to move on sooner."], "senses", (2, 3, 5), 3, SENSES),
    Exercise("wishes", "Kind wishes", "Wish people well, starting with yourself.", ["Read each line and mean it as much as you can today.", "It's fine if it feels odd at first."], "wishes", (3, 5, 10), 5),
]
BY_ID = {x.id: x for x in EXERCISES}


def moment(x: Exercise, t: float, total: float, pattern: str = "steady", skipped: int = 0) -> Moment:
    """``t`` seconds into a ``total`` second sitting."""
    if x.kind == "breath":
        steps = BREATHS.get(pattern, BREATHS["steady"])[1]
        cyc = sum(s[1] for s in steps)
        k, n = t % cyc, int(t // cyc)
        for i, (name, secs, a, b) in enumerate(steps):
            if k < secs:
                return Moment(name, "", a + (b - a) * smooth(k / secs), n * len(steps) + i, False)
            k -= secs
    if x.kind in ("count", "drift", "bell"):
        import math
        gap = max(60.0, total / 5)
        return Moment("", "", .5 - .45 * math.cos(t / (7 if x.kind == "drift" else 5) * math.pi / 1.6), min(int(t // gap), int(max(0.0, total - 30) // gap)) if x.kind == "bell" else 0)
    if x.kind == "steps":
        i = min(len(x.steps) - 1, int(t / total * len(x.steps)))
        return Moment(x.steps[i], "", None, i)
    if x.kind == "senses":
        each = total / len(x.steps)
        i = min(len(x.steps) - 1, int(t / each) + skipped)
        return Moment(x.steps[i], "", None, i)
    if x.kind == "muscle":
        each = 24.0
        i, k = int(t // each), t % each
        _, go, let = MUSCLES[i % len(MUSCLES)]
        return Moment(go, "Hold it gently", .25 + .75 * smooth(k / 2), 2 * i) if k < 7 else Moment(let, "Notice the difference", 1 - smooth((k - 7) / 4), 2 * i + 1)
    if x.kind == "eyes":
        cyc = sum(s for _, s in EYES)
        k, n = t % cyc, int(t // cyc)
        for i, (s, secs) in enumerate(EYES):
            if k < secs:
                return Moment(s, "", None, n * len(EYES) + i)
            k -= secs
    if x.kind == "wishes":
        flat = [(who, s) for who, ss in WISHES for s in ss]
        i = min(len(flat) - 1, int(t / total * len(flat)))
        return Moment(flat[i][1], flat[i][0], None, i, flat[i][1] == WISHES[i // 3][1][0])
    return Moment()


class Counter:
    """Counting breaths: Space for one to nine, Enter on the tenth."""

    def __init__(self):
        self.n, self.word = 0, ""

    def breath(self) -> None:
        self.n += 1
        self.word = ""
        if self.n >= 10:
            self.n, self.word = 0, "Past ten. Start again at one."

    def tenth(self) -> bool:
        ok = self.n == 9
        self.word = "Ten. Back to one." if ok else "Lost count? That's all right. Back to one."
        self.n = 0
        return ok
