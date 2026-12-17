"""Neutral facts for the logic drill: five per scene, so any of them can sit in one argument.
Every fact is an "is/are/has" clause so it can be negated mechanically (see ``negate``).

Each one has to make sense on its own, to anyone, the first time they read it: the logic is meant to be the
hard part, not working out what's being described.  So say what is happening ("the stove is being used to cook
dinner", not "the stove is packed"), use no trade words, and name whose or which when it isn't obvious."""

SCENES = [s.split("|") for s in """
the dog is asleep|the TV is on|the front door is locked|the baby is crying|the kitchen light is on
the stove is being used to cook dinner|the fridge is empty|the sink is full of dirty dishes|the kitchen window is open|the kitchen floor is wet
the road is covered in snow|the school is closed today|the bus is late|the car is almost out of gas|the traffic light is red
the grocery store is open|the store is out of bread|the store's parking lot is full|the cashier is new to the job|the shopping carts are all outside
the movie is sold out|the popcorn machine is broken|the movie theater is cold inside|the seats are comfortable|the movie is three hours long
the phone is out of battery|the phone is in the car|the phone's screen is cracked|the Wi-Fi is working|the laptop is plugged in
the printer is out of paper|the boss is on vacation|the office elevator is broken|the office is too hot|the coffee machine is being repaired
the restaurant is full|the soup is too salty|the waiter is new to the job|the restaurant is out of chicken|the music is too loud
the plane is delayed|the pilot is sick|the runway is covered in ice|the airport is crowded|the suitcase is too heavy
the teacher is sick|the math test is canceled|the classroom is locked|the homework is due today|the school bus is late
the doctor is busy|the waiting room is full|the patient is awake|the X-ray machine is broken|the test results are ready
the grass is wet|the flowers are blooming|the garden hose is broken|the garden gate is open|the apple tree is taller than the house
the tent is big enough for four people|the campfire is burning|the campers are out of food|the sleeping bags are dry|the flashlight is broken
the car is dirty|the car has a flat tire|the gas tank is full|the garage door is open|the car radio is broken
the score is tied|the goalkeeper is injured|the stadium is full|the home team is wearing red|the soccer field is muddy
the pool is heated|the lifeguard is watching the swimmers|the pool is crowded|the diving board is broken|the showers are cold
the beach is crowded|the ocean is cold|the sky is cloudy|the waves are big|the ice cream truck is at the beach
the bank is closed|the ATM is out of cash|the security camera is recording|the bank manager is at lunch|the bank's front window is broken
the party is outdoors|the music is loud|the balloons are blue|the guests are hungry|the birthday cake is chocolate
the cat is hungry|the cat's water bowl is empty|the cat is hiding under the bed|the litter box is clean|the bedroom door is open
the player is out of ammo|the player is low on health|the treasure chest is locked|the final boss is asleep|the game is paused
the computer has a virus|the computer is connected to the internet|the computer's storage is full|the keyboard is broken|the computer is ten years old
the website is down|the password is too short|the email is in the spam folder|the download is finished|the account is locked
the pizza is cold|the pizza has mushrooms on it|the delivery driver is lost|the drinks are free|the pizza place is open until midnight
the hotel is full|the hotel pool is closed|the room is on the top floor|the beds are uncomfortable|the breakfast is free
the library is quiet|the book is missing|the library's computers are all being used|the librarian is at lunch|the library card is expired
the museum is free to enter|the museum is crowded|the famous painting is fake|the gift shop is closed|the tour guide is sick
the singer is sick|the concert tickets are sold out|the concert is outdoors|the guitar is out of tune|the microphone is broken
the heater is broken|the windows are closed|the blankets are in the wash|the power is out|the house is cold
the bathtub is full of water|the toilet is clogged|the towels are dirty|the bathroom door is locked|the shampoo bottle is empty
the washing machine is broken|the clothes are wet|the laundry soap is all gone|the shirt has a stain on it|the socks are inside out
the money is missing|the security guard is asleep|the neighbor is lying to the police|the window is broken|the thief is wearing gloves
the ship is sinking|the captain is asleep|the lifeboats are missing|the sea is rough|the ship's radio is broken
the train is late|the train is full|the train tickets are expensive|the train station is being painted|the train has free Wi-Fi
the cows are in the barn|the tractor is broken|the barn door is open|the sheep are hungry|the farmer is sick
the lion is asleep|the monkeys are being loud|the zoo is crowded|the penguins are being fed|the snake is missing from its tank
the swing is broken|the slide is wet|the playground is empty|the sandbox is full of toys|the park gate is locked
the castle is under attack|the king is asleep|the castle gate is locked|the dragon is hungry|the knight is wearing armor
the astronaut is outside the spaceship|the spaceship is low on fuel|the spaceship's radio is broken|the oxygen tank is full|the spaceship is close to the moon
the bride is late|the groom is nervous|the wedding cake is too small|the wedding is outdoors|the wedding ring is missing
the gym is crowded|the treadmill is broken|the gym's showers are cold|the trainer is sick|the gym is open all night
the river is frozen|the bridge is closed|the boat has a hole in it|the fishing rod is broken|the river is full of trash
the bakery is out of bread|the cookies are hot|the baker is on vacation|the cupcakes are free today|the bakery has a long line
the barber is on vacation|the barbershop is full|the scissors are dull|the hair dye is green|the haircuts are half price
the roommate is at work|the rent is overdue|the apartment is messy|the neighbors are being loud|the apartment key is missing
the toy store is closed|the escalator is broken|the mall is crowded|the shoes are on sale|the food court is being cleaned
the picnic blanket is dirty|the lemonade is warm|the park is full of geese|the picnic table is broken|the sandwiches are soggy
the mailbox is full|the package is too big for the mailbox|the post office is closed|the letter is missing a stamp|the mail carrier is on vacation
the bike is locked to a fence|the bike chain is rusty|the bike helmet is too small|the bike path is covered in mud|the bike has a flat tire
the main actor is sick|the TV show is canceled|the TV show is based on a true story|the last episode is two hours long|the villain is the hero's brother
""".strip().split("\n")]


def negate(clause: str) -> str:
    for a, b in ((" is ", " isn't "), (" are ", " aren't "), (" has ", " doesn't have ")):
        if a in clause:
            return clause.replace(a, b, 1)
    raise ValueError(clause)


# ---- kinds of things, as a tree, so the app knows which conclusions are true in real life.
# The syllogism drill uses that for its traps: silly-but-sound and true-but-unsound.
TREE = {
    "living things": {
        "animals": {
            "mammals": {"dogs": {"poodles": {}, "bulldogs": {}}, "whales": {}, "bats": {}, "horses": {"ponies": {}}},
            "birds": {"parrots": {}, "penguins": {}, "owls": {}},
            "fish": {"sharks": {}, "goldfish": {}},
            "insects": {"beetles": {"ladybugs": {}}, "ants": {}, "butterflies": {}},
            "reptiles": {"snakes": {"cobras": {}}, "lizards": {}, "crocodiles": {}},
        },
        "plants": {"trees": {"oak trees": {}, "palm trees": {}}, "flowers": {"roses": {}, "tulips": {}}, "cactuses": {}},
    },
    "machines": {
        "vehicles": {"cars": {"taxis": {}, "police cars": {}}, "trains": {}, "motorcycles": {}},
        "computers": {"laptops": {}, "game consoles": {}},
        "clocks": {"alarm clocks": {}},
    },
    "buildings": {"castles": {}, "libraries": {}, "houses": {}, "lighthouses": {}, "skyscrapers": {}},
    "musical instruments": {"guitars": {"electric guitars": {}}, "pianos": {}, "drums": {}, "flutes": {}},
    "foods": {"cheeses": {}, "soups": {}, "breads": {"bagels": {}}, "cakes": {"cupcakes": {}}},
    "books": {"novels": {"mystery novels": {}}, "dictionaries": {}, "cookbooks": {}},
    "pieces of furniture": {"chairs": {"rocking chairs": {}}, "tables": {"coffee tables": {}}, "beds": {"bunk beds": {}}},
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
