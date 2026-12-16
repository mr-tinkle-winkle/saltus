"""Neutral facts for the logic drill: five per scene, so any of them can sit in one argument.
Every fact is an "is/are/has" clause so it can be negated mechanically (see ``negate``)."""

SCENES = [s.split("|") for s in """
the server is down|the red light is on|the backup is running|the admin is in the building|the queue is full
the gate is locked|the guard is on duty|the dog is outside|the lamp is lit|the truck is in the yard
the oven is hot|the timer is running|the kitchen is empty|the fan is on|the bread is ready
the train is late|the platform is crowded|the signal is red|the café is open|the crew is on strike
the match is tied|the crowd is loud|the captain is injured|the clock is stopped|the roof is closed
the river is high|the bridge is closed|the pump is working|the road is wet|the ferry is in port
the vault is sealed|the alarm is armed|the manager is away|the camera is recording|the key is missing
the battery is flat|the screen is dark|the charger is plugged in|the phone is in the car|the signal is weak
the tent is up|the fire is out|the path is marked|the stove is packed|the guide is awake
the printer is jammed|the tray is empty|the office is closed|the report is finished|the light is blinking
the engine is cold|the hood is open|the mechanic is busy|the tire is flat|the garage is full
the theater is sold out|the lead is sick|the stage is dark|the band is warming up|the curtain is down
the patch is live|the servers are stable|the bug is fixed|the forum is angry|the old build is gone
the lab is sterile|the freezer is on|the sample is safe|the technician is trained|the seal is intact
the shop is open|the sign is lit|the till is full|the owner is upstairs|the delivery is early
the flight is delayed|the gate is open|the pilot is rested|the runway is icy|the crew is complete
the boss is enraged|the shield is down|the healer is alive|the timer is red|the door is sealed
the lake is frozen|the rink is busy|the heater is on|the cabin is warm|the snow is deep
the case is closed|the witness is lying|the file is missing|the detective is home|the window is broken
the garden is dry|the sprinkler is on|the shed is locked|the roses are in bloom|the hose is cracked
the museum is quiet|the tour is over|the statue is covered|the guard is asleep|the elevator is broken
the tower is powered|the drawbridge is up|the moat is full|the archers are ready|the king is away
the class is canceled|the room is locked|the teacher is ill|the projector is on|the hallway is quiet
the ship is docked|the anchor is down|the cargo is loaded|the captain is ashore|the tide is out
the mic is live|the host is ready|the stream is laggy|the chat is slow|the door is shut
the reactor is stable|the coolant is flowing|the alarm is silent|the crew is calm|the valve is open
the mill is running|the wind is strong|the sacks are full|the miller is tired|the cart is gone
the pool is heated|the cover is off|the lifeguard is here|the gate is shut|the water is clear
the market is busy|the stall is empty|the fish is fresh|the rain is heavy|the square is blocked
the code is clean|the tests are green|the branch is merged|the build is slow|the reviewer is online
the cat is hungry|the bowl is empty|the neighbor is home|the door is ajar|the radio is on
the elevator is stuck|the lobby is dark|the generator is on|the super is here|the stairs are wet
the arena is full|the match is live|the champion is tired|the referee is new|the ring is wet
the beacon is lit|the pass is clear|the scouts are back|the camp is quiet|the horses are fed
the safe is open|the safe room is empty|the laser is off|the inside man is ready|the van is close
the court is booked|the net is down|the lights are on|the coach is early|the floor is wet
the film is rolling|the set is quiet|the actor is ready|the lens is clean|the light is right
the attic is dry|the roof is sound|the boxes are safe|the ladder is out|the hatch is open
the drone is charged|the sky is clear|the pilot is certified|the field is empty|the link is strong
the choir is ready|the organ is tuned|the hall is full|the candles are lit|the priest is late
the plant is healthy|the soil is damp|the window is open|the pot is heavy|the shelf is full
the mine is closed|the shaft is flooded|the lamps are out|the elevator is working|the foreman is gone
the vote is final|the count is close|the hall is locked|the press is waiting|the chair is absent
the puzzle is solved|the vault door is open|the music is playing|the floor is glowing|the statue is facing north
the soup is salty|the chef is angry|the critic is here|the kitchen is loud|the menu is new
the tunnel is clear|the fan is spinning|the track is dry|the train is moving|the driver is alert
the sensor is faulty|the door is stuck|the panel is open|the wire is loose|the fuse is blown
the island is safe|the radio is working|the raft is ready|the storm is over|the signal fire is lit
""".strip().split("\n")]


def negate(clause: str) -> str:
    for a, b in ((" is ", " isn't "), (" are ", " aren't ")):
        if a in clause:
            return clause.replace(a, b, 1)
    raise ValueError(clause)


# ---- kinds of things, as a tree, so the app knows which conclusions are true in real life.
# The syllogism drill uses that for its traps: silly-but-sound and true-but-unsound.
TREE = {
    "living things": {
        "animals": {
            "mammals": {"dogs": {"poodles": {}, "greyhounds": {}}, "whales": {"orcas": {}}, "bats": {}, "horses": {"ponies": {}}},
            "birds": {"parrots": {"macaws": {}}, "penguins": {}, "owls": {}},
            "fish": {"sharks": {}, "salmon": {}},
            "insects": {"beetles": {"ladybirds": {}}, "ants": {}, "moths": {}},
            "reptiles": {"snakes": {"cobras": {}}, "lizards": {"geckos": {}}},
        },
        "plants": {"trees": {"oaks": {}, "pines": {}}, "flowers": {"roses": {}, "tulips": {}}, "cacti": {}},
    },
    "machines": {
        "vehicles": {"cars": {"taxis": {}}, "trains": {}, "bicycles": {"unicycles": {}}},
        "computers": {"laptops": {}, "game consoles": {}},
        "clocks": {"alarm clocks": {}},
    },
    "buildings": {"castles": {}, "libraries": {}, "houses": {"cottages": {}}, "lighthouses": {}},
    "instruments": {"guitars": {"banjos": {}}, "pianos": {}, "drums": {"snares": {}}, "flutes": {}},
    "foods": {"cheeses": {"cheddars": {}}, "soups": {}, "breads": {"bagels": {}}, "cakes": {}},
    "books": {"novels": {"mysteries": {}}, "dictionaries": {}, "atlases": {}},
    "furniture pieces": {"chairs": {"stools": {}}, "tables": {"desks": {}}, "beds": {}},
}
ANCESTORS: dict[str, frozenset] = {}


def _walk(tree, above):
    for k, sub in tree.items():
        ANCESTORS[k] = frozenset(above | {k})
        _walk(sub, above | {k})


_walk(TREE, frozenset())
NOUNS = list(ANCESTORS)


def really(q: str, a: str, b: str) -> bool:
    """Is 'all/no/some/some-not a are b' actually true?"""
    under, over = b in ANCESTORS[a], a in ANCESTORS[b]
    return {"all": under, "no": not (under or over), "some": under or over, "somenot": not under}[q]
