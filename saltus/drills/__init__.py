from .check import Matrices, NewRules, Search, Updating
from .control import ColourClash, RuleSwitch, StopSignal
from .iq import IQTest
from .memory import ComplexSpan, NBack
from .reason import Assumptions, Dropped, Flaws, Logic, Relational
from .repro import ColourMemory, Interval, Pitch, Rhythm
from .spatial import Folding, Rotation
from .vision import FieldOfView, ObjectTracking

TRAINING = [FieldOfView, ObjectTracking, NBack, ComplexSpan, RuleSwitch, StopSignal, ColourClash,
            Relational, Logic, Flaws, Assumptions, Dropped, Rotation, Folding, Interval, Pitch, Rhythm, ColourMemory]
CHECK = [Updating, Search, Matrices, NewRules]
DRILLS = {d.id: d for d in TRAINING + CHECK + [IQTest]}
GROUPS = ["Vision", "Memory", "Control", "Reasoning", "Spatial", "Precision"]
