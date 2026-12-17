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
Every single time {p}, {q}.
If it's true that {p}, it's true that {q}.
As long as {p}, {q}.
{Q} as long as {p}.
Provided {p}, {q}.
{Q}, provided {p}.
If you find that {p}, you'll find that {q}.
If {p}, you can count on this: {q}.
On any day when {p}, {q}.
If it turns out that {p}, then {q}.
If at any point {p}, {q}.
{Q} any time {p}.
If {p}, then it's always true that {q}.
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
Only if {q} can it be true that {p}.
{P} only when {q}.
Unless {q}, {np}.
{Np} unless {q}.
If {nq}, {np}.
{Np} if {nq}.
Whenever {nq}, {np}.
It's never true that {p} while {nq}.
You'll never see a time when {p} but {nq}.
Either {np} or {q}, or both.
The only way it can be true that {p} is if {q}.
The only time {p} is when {q}.
It can't be true that {p} unless {q}.
These two never happen together: {p}, and {nq}.
For it to be true that {p}, it must be true that {q}.
It isn't possible that {p} and also {nq}.
{P}? Only if {q}.
If it turned out that {nq}, it couldn't be true that {p}.
It has to be true that {q} before it can be true that {p}.
If it isn't true that {q}, it can't be true that {p}.
Nobody has ever found that {p} when {nq}, because it can't happen.
If you know for sure that {nq}, you also know that {np}.
{Q}, or else {np}.
{P}? That can't happen unless {q}.""".split("\n")

BICOND = """{P} if and only if {q}.
{P} exactly when {q}, and at no other time.
If {p}, {q}, and if {q}, {p}.
{P} whenever {q}, and only then.
Either both are true or neither is: {p}, and {q}.
{P} every time {q}, and at no other time.
You never get one without the other: {p}, and {q}.
{P} when {q}, and never when {nq}.
If {p}, {q}; if {np}, {nq}.
These are always both true or both false: {p}, and {q}.
Every time {p}, {q}, and every time {q}, {p}.
Whenever one of these is true, so is the other: {p}; {q}.""".split("\n")

OR_INCL = """At least one of these is true: {p}, or {q}.
Either {p}, or {q}, or both.
{P} or {q}, and possibly both.
One way or another, {p} or {q}, maybe both at once.
It can't be true that {np} and also that {nq}.
They can't both be false: {p}; {q}.
{P} and/or {q}.
One of these is true, at the very least: {p}, or {q}.
We know {p} or {q}. It could even be both.
One of these is true, if not both: {p}, or {q}.
Of these two, one or both are true: {p}; {q}.
It's the first, the second, or both: {p}, or {q}.
There's no chance that {np} and {nq} at the same time.
{P}, or {q}, or both of those.
It's impossible for both of these to be false: {p}; {q}.
You can be sure that one of these is true, and maybe both: {p}, or {q}.""".split("\n")

OR_EXCL = """Exactly one of these is true: {p}, or {q}.
Either {p}, or {q}, but not both.
{P} or {q}. It's always one of them, and never both.
One of these is true, and only one: {p}, or {q}.
It's one or the other, and it can't be both: {p}, or {q}.
Just one of these two is true, and the other isn't: {p}; {q}.
There are two options, and just one can be right: {p}, or {q}.
{P} or {q}. It has to be one, and it can't be both.
Of these two, one is true and the other is false: {p}; {q}.
If one of these is true the other is false, and one of them is true: {p}, or {q}.
It has to be one of these, but it can't be both: {p}, or {q}.
Only one of these is true, and one of them has to be: {p}, or {q}.""".split("\n")

NOT_BOTH = """It's not true that {p} and {q} at the same time.
These can't both be true: {p}; {q}.
At most one of these is true: {p}, or {q}.
{P} and {q}? Not together, though possibly neither.
You can't have both of these at once: {p}, and {q}.
At least one of these is false: {p}; {q}.
No more than one of these is true: {p}, or {q}.
It never happens that {p} while {q}.
It's impossible for both of these to be true: {p}, and {q}.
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
I went and looked, and {x}.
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
It's a fact that {x}.
Someone just confirmed that {x}.""".split("\n")

SO = """So {x}.
Therefore, {x}.
That means {x}.
It follows that {x}.
So it must be true that {x}.
So now we know that {x}.
Which tells us that {x}.
From that, we can conclude that {x}.
That proves {x}.
So we can be sure that {x}.
So there's only one conclusion: {x}.
That guarantees that {x}.
So it can't be any other way: {x}.
In other words, it has to be true that {x}.
Put that together and you get this: {x}.
So, without needing to look, we know {x}.
That leaves no doubt that {x}.
Which can only mean that {x}.
So {x}. No other possibility remains.
That's enough to show that {x}.
So it has to be the case that {x}.
So I can say for certain that {x}.""".split("\n")

# conclusion first, then the reasons
CLAIM_FIRST = """{X}. Here's why.
{X}, and I can prove it.
It has to be true that {x}. Look at the facts.
I say {x}. My reasons:
{X}. Think it through.
We can be sure that {x}. After all:
There's no question that {x}. Consider:
{X}. You can tell from what we know.
Clearly, {x}. Here's how you can tell.
It must be true that {x}. The reasoning is simple.
My conclusion is that {x}. This is why.
Without even checking, I know {x}.""".split("\n")

ALL = """All {a} are {b}.
Every single one of the {a} is also one of the {b}.
There are no {a} that aren't {b}.
{A} are {b}, without exception.
If you pick out any of the {a}, you've picked one of the {b}.
Only {b} are {a}.
You won't find {a} that aren't {b}.
Nothing can be one of the {a} unless it's one of the {b}.
The {a} all belong to the {b}.
If it's true that something is one of the {a}, it's also one of the {b}.
Nothing except {b} can be {a}.
Whatever is one of the {a} is also one of the {b}.
There's no exception: {a} are always {b}.
To be one of the {a}, a thing has to be one of the {b}.
Anything that isn't one of the {b} isn't one of the {a} either.""".split("\n")
NO = """No {a} are {b}.
None of the {a} are {b}.
There isn't a single example of {a} that are {b}.
{A} are never {b}.
Nothing is both one of the {a} and one of the {b}.
Not one of the {a} is also one of the {b}.
The {a} and the {b} don't overlap at all.
If something is one of the {a}, it isn't one of the {b}.
{A} and {b} are completely separate.
You'll never find {a} that are {b}.
Being one of the {a} rules out being one of the {b}.
All {a} are something other than {b}.""".split("\n")
SOME = """Some {a} are {b}.
At least a few {a} are {b}.
There are {a} that are {b}.
Certain {a} are {b}.
Some of the {a} are also {b}.
You can find {a} that are {b}.
One or more of the {a} are {b}.
It's not true that no {a} are {b}.
Some things are both {a} and {b}.
{A} are sometimes {b}.
At least one of the {a} is also one of the {b}.
A number of {a} are {b}.""".split("\n")
SOMENOT = """Some {a} aren't {b}.
At least a few {a} aren't {b}.
There are {a} that aren't {b}.
Not all {a} are {b}.
Certain {a} aren't {b}.
Not every one of the {a} is one of the {b}.
You can find {a} that aren't {b}.
Some of the {a} are something other than {b}.
One or more of the {a} aren't {b}.
It's false that all {a} are {b}.
{A} aren't always {b}.
At least one of the {a} isn't one of the {b}.""".split("\n")
