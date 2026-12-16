"""Hand-written sentence frames for the formal-logic drill.

{p} {q} are facts, {np} {nq} their negations; a capital first letter capitalises the sentence.
Every COND frame means exactly "p -> q" -- including the ones that put q first."""

COND_EASY = """If {p}, {q}.
If {p}, then {q}.
{Q} if {p}.
Whenever {p}, {q}.
{Q} whenever {p}.
Every time {p}, {q}.
Any time {p}, {q}.
{Q} every time {p}.
When {p}, {q}, without exception.
In every case where {p}, {q}.
If it's true that {p}, it's true that {q}.
As long as {p}, {q}.
{Q} as long as {p}.
Provided {p}, {q}.
{Q}, provided {p}.
If you find that {p}, you'll find that {q}.
If {p}, you can count on this: {q}.
On any day when {p}, {q}.
Should it turn out that {p}, then {q}.
If ever {p}, {q}.
{Q} in every case where {p}.
Any situation where {p} is one where {q}.
Show me a time when {p}, and I'll show you a time when {q}.
If {p}, that settles it: {q}.
Once you know that {p}, you can be sure that {q}.
If {p}, it has to be that {q}.
There's a rule here: if {p}, {q}.
It works like this: when {p}, {q}.
The fact that {p} would be enough to tell you that {q}.
Knowing that {p} would be enough to know that {q}.
Assume {p}, and you must also accept that {q}.
Each time it happens that {p}, it also happens that {q}.
If {p}, {q}. That never fails.
For every occasion when {p}, {q}.
Without fail, when {p}, {q}.""".split("\n")

COND_HARD = """{P} only if {q}.
Only if {q} can it be that {p}.
{P} only when {q}.
Unless {q}, {np}.
{Np} unless {q}.
If {nq}, {np}.
{Np} if {nq}.
Whenever {nq}, {np}.
It's never the case that {p} while {nq}.
You'll never see a time when {p} but {nq}.
Either {np} or {q}, or both.
The only way {p} is if {q}.
The only times {p} are times when {q}.
It can't be that {p} unless {q}.
There's no such thing as {p} and {nq} at once.
For it to be true that {p}, it must be true that {q}.
It isn't possible that {p} and yet {nq}.
{P}? Only if {q}.
Were it the case that {nq}, it couldn't be that {p}.
That {q} is a requirement for it to be the case that {p}.
Without it being true that {q}, it can't be true that {p}.
Nobody has ever found that {p} when {nq}, because it can't happen.
Rule out that {q}, and you've ruled out that {p}.
{Q}, or else {np}.
It takes {q_that} for it to be possible that {p}.""".replace("{q_that}", "the fact that {q}").split("\n")

BICOND = """{P} if and only if {q}.
{P} exactly when {q}, and at no other time.
If {p}, {q}, and if {q}, {p}.
{P} whenever {q}, and only then.
Either both are true or neither is: {p}, and {q}.
{P} in all the cases where {q}, and in no others.
You never get one without the other: {p}, and {q}.
{P} when {q}, and never otherwise.
If {p}, {q}; if {np}, {nq}.
Two facts always stand or fall together: {p}, and {q}.
{Q} just in case {p}, and the same holds the other way round.
Whenever one of these is true, so is the other: {p}; {q}.""".split("\n")

OR_INCL = """At least one of these is true: {p}, or {q}.
Either {p}, or {q}, or both.
{P} or {q}, and possibly both.
One way or another, {p} or {q}, maybe both at once.
It can't be that {np} and also {nq}.
They can't both be false: {p}; {q}.
{P} and/or {q}.
At a minimum, one of these holds: {p}, or {q}.
We know {p} or {q}. It could even be both.
One of these is true, if not both: {p}, or {q}.
Of these two, no fewer than one is true: {p}; {q}.
It's the first, the second, or both: {p}, or {q}.
There's no chance that {np} and {nq} together.
{P}, or {q}, or the two together.
Rule out both being false: {p}, or {q}.
You can be sure that one or more of these is so: {p}, or {q}.""".split("\n")

OR_EXCL = """Exactly one of these is true: {p}, or {q}.
Either {p}, or {q}, but not both.
{P} or {q}, never both and never neither.
One and only one of these holds: {p}, or {q}.
It's one or the other, and it can't be both: {p}, or {q}.
Precisely one of these two is so: {p}; {q}.
There are two options, and just one can be right: {p}, or {q}.
{P} or {q}. It has to be one, and it can't be both.
Of these two, one is true and the other is false: {p}; {q}.
If one of these is true the other is false, and one of them is true: {p}, or {q}.
Not both and not neither: {p}, or {q}.
A single one of these is the case: {p}, or {q}.""".split("\n")

NOT_BOTH = """It's not the case that {p} and {q} at the same time.
These can't both be true: {p}; {q}.
At most one of these is true: {p}, or {q}.
{P} and {q}? Not together, though possibly neither.
You can't have both of these at once: {p}, and {q}.
At least one of these is false: {p}; {q}.
No more than one of these holds: {p}, or {q}.
It never happens that {p} while {q}.
Both together is impossible: {p}, and {q}.
One of these could be true, or neither, but not both: {p}; {q}.
There's no way that {p} and {q} at once.
If you accept one of these you must reject the other: {p}; {q}. You could also reject both.""".split("\n")

FACT = """{X}.
As it happens, {x}.
And {x}.
Now, {x}.
We know that {x}.
I checked, and {x}.
It turns out {x}.
Right now, {x}.
Today, {x}.
I can see that {x}.
Everyone agrees that {x}.
The log says {x}.
And sure enough, {x}.
I've just heard that {x}.
At this moment, {x}.
There's no doubt that {x}.
This much is certain: {x}.
Well, {x}.
I'm told, reliably, that {x}.
In this case, {x}.
Here, {x}.
And look: {x}.
Let's take it as given that {x}.
The report confirms that {x}.""".split("\n")

SO = """So {x}.
Therefore, {x}.
That means {x}.
It follows that {x}.
So it must be that {x}.
Hence {x}.
Which tells us that {x}.
From that, we can conclude that {x}.
That proves {x}.
So we can be sure that {x}.
So there's only one conclusion: {x}.
That guarantees that {x}.
Then {x}, necessarily.
In other words, it has to be true that {x}.
Put those together and {x}.
So, without needing to look, we know {x}.
That leaves no doubt that {x}.
Which can only mean that {x}.
So {x}. No other possibility remains.
That's enough to show that {x}.
It must be, then, that {x}.
So I can say for certain that {x}.""".split("\n")

# conclusion first, then the reasons
CLAIM_FIRST = """{X}. Here's why.
{X}, and I can prove it.
It has to be that {x}. Look at the facts.
I say {x}. My reasons:
{X}. Think it through.
We can be sure that {x}. After all:
There's no question that {x}. Consider:
{X}. That much follows from what we know.
Clearly, {x}. To see it:
It must be that {x}. The reasoning is simple.
My conclusion is that {x}. The grounds:
Without even checking, I know {x}.""".split("\n")

ALL = """All {a} are {b}.
Every last one of the {a} is among the {b}.
There are no {a} that aren't {b}.
{A} are {b}, without exception.
If you pick out any of the {a}, you've picked one of the {b}.
Only {b} are {a}.
You won't find {a} that aren't {b}.
Nothing counts among the {a} unless it's among the {b}.
The {a} all belong to the {b}.
Each and every member of the {a} is a member of the {b}.
None but {b} are {a}.
Whatever is one of the {a} is also one of the {b}.
The whole group of {a} sits inside the group of {b}.
To be among the {a}, a thing has to be among the {b}.
Anything outside the {b} is outside the {a} too.""".split("\n")
NO = """No {a} are {b}.
None of the {a} are {b}.
There isn't a single case of {a} being {b}.
{A} are never {b}.
Nothing is both one of the {a} and one of the {b}.
Not one of the {a} is among the {b}.
The {a} and the {b} don't overlap at all.
If something is one of the {a}, it isn't one of the {b}.
{A} and {b} have no members in common.
You'll never find {a} that are {b}.
Being one of the {a} rules out being one of the {b}.
All {a} fall outside the {b}.""".split("\n")
SOME = """Some {a} are {b}.
At least a few {a} are {b}.
There are {a} that are {b}.
Certain {a} are {b}.
Some of the {a} are among the {b}.
You can find {a} that are {b}.
One or more of the {a} are {b}.
It's not true that no {a} are {b}.
The {a} and the {b} overlap somewhere.
{A} are sometimes {b}.
There exist {a} which are also {b}.
A number of {a} are {b}.""".split("\n")
SOMENOT = """Some {a} aren't {b}.
At least a few {a} aren't {b}.
There are {a} that aren't {b}.
Not all {a} are {b}.
Certain {a} aren't {b}.
Not every one of the {a} is among the {b}.
You can find {a} that aren't {b}.
Some of the {a} fall outside the {b}.
One or more of the {a} aren't {b}.
It's false that all {a} are {b}.
{A} aren't always {b}.
There exist {a} which aren't {b}.""".split("\n")
