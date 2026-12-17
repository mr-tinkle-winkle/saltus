"""Informal flaws.  Each type has SETUPS x PUNCHES that commit the flaw (256 phrasings from 32
written lines), and TWINS that use the same trigger words without committing it, so spotting
"nobody has proven" or "everyone agrees" never gives the answer away.

Twins end in a shared ANSWER (a real reply to the reason given) or CASE (the reason itself)."""

LABELS = {
    "strawman": ("Strawman", "It attacks a distorted version of what was said."),
    "adhominem": ("Attacks the person", "Who says it has nothing to do with whether it's right."),
    "tuquoque": ("“You do it too”", "Someone failing to follow their own advice doesn't make the advice wrong."),
    "redherring": ("Changes the subject", "What's brought up has nothing to do with the question."),
    "dilemma": ("False choice", "It pretends there are only two options."),
    "slope": ("Slippery slope", "Nothing shows that the first step leads to the rest."),
    "circular": ("Circular", "The reason is just the conclusion in other words."),
    "popularity": ("Appeal to popularity", "How many people believe it isn't evidence for it."),
    "authority": ("Irrelevant expert", "That person's fame or skill has nothing to do with this."),
    "burden": ("Shifts the burden", "Not being disproven isn't the same as being shown true."),
    "posthoc": ("After, so because of", "One thing following another doesn't show it was the cause."),
    "hasty": ("Too few examples", "The sample is far too small for a claim that big."),
    "none": ("Nothing wrong", "The reasons are about the actual question, and they do support the conclusion."),
}
# types close enough that a fair-minded person could defend either: never offered together
OVERLAP = {
    "strawman": {"slope", "redherring"}, "adhominem": {"tuquoque", "redherring", "authority"},
    "tuquoque": {"adhominem", "redherring"}, "redherring": {"adhominem", "tuquoque", "strawman", "authority"},
    "dilemma": {"slope"}, "slope": {"dilemma", "strawman", "posthoc"}, "circular": set(),
    "popularity": {"authority", "hasty"}, "authority": {"popularity", "redherring", "adhominem"},
    "burden": set(), "posthoc": {"hasty", "slope"}, "hasty": {"posthoc", "popularity"},
}
REPLY = ("strawman", "adhominem", "tuquoque", "redherring", "slope")   # answer someone else's argument


def _l(s):
    return [x for x in s.strip().split("\n")]


CLAIMS = _l("""
{Claim}, because {why}.
{Why}. That's why {claim}.
I think {claim}. After all, {why}.
My view is that {claim}: {why}.
Hear me out: {claim}. {Why}.
{Why}, so {claim}.
If you ask me, {claim}. The reason is that {why}.
Here's my proposal: {claim}. {Why}.
I've thought about it, and {claim}. {Why}.
Since {why}, {claim}.
It's simple. {Why}, and so {claim}.
I'd argue that {claim}, given that {why}.
Look, {why}. I really think {claim}.
I'll say it again: {claim}. {Why}, remember.
{Claim}. Why? Because {why}.
Let me put it plainly. {Why}. So {claim}.""")

ANSWER = _l("""
But {rebut}, so that reason doesn't hold up.
The trouble is that {rebut}.
In fact, {rebut}, which takes away the main reason for it.
But look at the facts: {rebut}.
I don't agree, because {rebut}.
However, {rebut}. That leaves the case looking thin.
What everyone's missing is that {rebut}.
The reason given doesn't work, since {rebut}.
I looked into it, and {rebut}.
But {rebut}. Without that reason, what's left?
That would convince me, except that {rebut}.
I'd say no, and here's why: {rebut}.
It's a fair worry, but {rebut}.
Before we decide, we should know that {rebut}.
Actually, {rebut}, so I think we can leave things as they are.
The answer to that is short: {rebut}.""")

CASE = _l("""
{Why}, and that's reason enough to try it.
What persuades me is that {why}.
The case for it is that {why}.
I'm for it because {why}.
{Why}. That's the problem we're trying to solve.
The point is that {why}.
Judge it on this: {why}.
My reason is different: {why}.
The thing to look at is the problem itself, which is that {why}.
I back it since {why}.
{Why}, and this would deal with that.
It comes down to the fact that {why}.
The evidence I'd point to is that {why}.
What matters is whether it helps, and I think it would: {why}.
So consider the actual reason: {why}.
I'd rather rest it on this: {why}.""")

FLAWED = {
"strawman": (_l("""
So {N} thinks {extreme}.
What {N} is really saying is that {extreme}.
Apparently {extreme}, according to {N}.
In other words, {N} believes {extreme}.
So we're being told that {extreme}.
{N} wants us to accept that {extreme}.
Oh, so now {extreme}?
Listen to {N}: {extreme}!
Let's be clear about what {N} means: {extreme}.
There you have it. {N} says {extreme}.
Translation: {extreme}.
So {N}'s big idea is that {extreme}.
Imagine thinking {extreme}. That's {N} for you.
{N} has just told this whole room that {extreme}.
If we follow {N}, {extreme}.
I can't believe {N} would claim that {extreme}."""), _l("""
That's ridiculous, so I'm against it.
Nobody sensible could agree to that.
I won't support anything so extreme.
You only have to say it aloud to see it's wrong.
Well, I for one disagree completely.
Surely we can all see how absurd that is.
That would be a disaster, so the answer is no.
I think most of us would reject that at once.
It's hard to imagine a worse idea.
I can't get behind a plan like that.
That goes miles too far, so let's drop it.
No reasonable person would want that.
Let's vote against this nonsense.
What a terrible way to run things.
That would ruin everything, so it has to be refused.
And that's exactly why {N} is wrong.""")),
"adhominem": (_l("""
This is coming from someone who {trait}.
Let's remember that {N} {trait}.
{N} {trait}, you know.
Isn't this the same {N} who {trait}?
Before we go on, I should mention that {N} {trait}.
Consider the source. {N} {trait}.
Everyone here knows {N} {trait}.
I would listen, but {N} {trait}.
Remind me, who's saying this? Oh yes: {N}, who {trait}.
It's worth knowing that {N} {trait}.
I hate to bring it up, but {N} {trait}.
Have you met {N}? {N} {trait}.
We're taking suggestions from {N} now? {N} {trait}.
Let me tell you something about {N}. {N} {trait}.
Interesting. And yet {N} {trait}.
Someone has to say it: {N} {trait}."""), _l("""
So I think we can ignore the idea.
That tells you all you need to know about the plan.
Why would the idea be any good?
So no, it's a bad proposal.
I rest my case.
That's reason enough to vote it down.
So the argument can't be worth much.
You can see why I'm not convinced.
So let's not waste time on it.
With a record like that, the plan has to be wrong.
That settles whether we should do it.
So forget it.
An idea from there is no idea at all.
So whatever was just said, the opposite is probably true.
I don't need to hear the rest to know it's wrong.
That's the problem with the proposal.""")),
"tuquoque": (_l("""
Funny, because {N} doesn't act like it.
{N} has never once lived by that.
And yet {N} did the exact opposite last week.
Watch what {N} does, not what {N} says.
{N} broke that very rule the last time it came up.
That's rich. {N} argued against it only last year.
{N} doesn't even do that at home.
When it was {N}'s turn, none of that seemed to matter.
Strange how {N} never follows this advice.
Last time, {N} was the one doing it wrong.
I've seen {N} do precisely what this is meant to stop.
{N} is the worst offender of all of us.
{N} should look in the mirror first.
Practice what you preach, {N}.
Didn't {N} do just the reverse in the spring?
This from {N}, who does the very thing being complained about."""), _l("""
So there's clearly nothing in it.
So it can't be right.
That shows the idea is wrong.
So we've no reason to do it.
That's the end of the argument as far as I'm concerned.
So the proposal falls apart.
If it were a good idea, {N} would already be doing it.
So I'm voting no.
Case closed.
So I don't see why the rest of us should accept it.
That proves it's a bad plan.
So the point is worthless.
You can't expect me to believe it after that.
So it's false, plain and simple.
That's all the answer it needs.
So let's throw it out.""")),
"redherring": (_l("""
What about the fact that {side}?
You know what's really bothering me? {Side}.
Meanwhile, {side}.
Has anyone noticed that {side}?
That may be, but {side}.
Let's talk about what matters: {side}.
I'd like to point out that {side}.
All I know is that {side}.
Well, {side}, for a start.
And what are we doing about this: {side}?
It's odd that nobody mentions that {side}.
Never mind that now. {Side}.
Speaking of which, {side}.
Can we take a moment to admit that {side}?
I hear you, but {side}.
Here's something else: {side}."""), _l("""
So I can't support this.
So I think the answer has to be no.
That's why I'm against the idea.
So it's clearly the wrong move.
With that going on, the proposal makes no sense.
So let's reject it.
That tells you the plan is a mistake.
I think that answers the question.
So no, I don't agree.
Given that, I'd vote against it.
So the argument fails.
Until you explain that, you've lost the argument.
That's my reply to the proposal.
So there goes that idea.
Which is exactly why it won't work.
So we should leave things as they are.""")),
"slope": (_l("""
Start down that road and {slope}.
You know how this goes: {slope}.
Today it's this. But {slope}.
Let that happen and {slope}.
I can see the future, and {slope}.
Give an inch and {slope}.
It sounds harmless until {slope}.
It never stops at one step: {slope}.
Say yes to this and {slope}.
Once that door's open, {slope}.
Mark my words: {slope}.
Just wait: {slope}.
It begins like this, and {slope}.
Allow it once and {slope}.
That's only the beginning, because {slope}.
First we agree to this, and {slope}."""), _l("""
So we can't take even the first step.
That's where this leads, so I'm against it.
So the only safe answer is no.
Is that what you want?
We have to stop it here.
That's why it must be refused.
I won't be part of that.
So let's not begin.
Don't say you weren't warned.
That's the real cost of saying yes.
So I have to oppose it.
Better to end it now.
We'd be mad to agree to that.
So this small change is far too dangerous.
There's no stopping it after that, so vote no.
That's reason enough to turn it down.""")),
"dilemma": (_l("""
Either {claim}, or {doom}.
We have two choices: {claim}, or {doom}.
It's simple. {Claim}, or {doom}.
There are just two ways this can go. {Claim}, or {doom}.
Pick one: {claim}, or {doom}.
If it isn't agreed that {claim}, {doom}.
{Claim}. Otherwise, {doom}.
Let's face it: {claim}, or else {doom}.
It's one or the other. {Claim}, or {doom}.
You're either with me that {claim}, or you're happy that {doom}.
Say no, and {doom}. Say yes, because {claim}.
I see only two futures. In one, we accept that {claim}. In the other, {doom}.
The question is whether {claim} or {doom}.
On one side: {claim}. On the other: {doom}. That's it.
There's no middle ground. {Claim}, or {doom}.
Ask yourself which you'd prefer: that {claim}, or that {doom}."""), _l("""
I know which one I'd choose.
So the choice is obvious.
Nobody wants the second, so it has to be the first.
Put like that, there's nothing to discuss.
So you have to agree with me.
I don't see how anyone could pick the other.
So we really have no choice.
That makes it an easy decision.
So it has to be a yes.
Which side are you on?
We can't have that, so let's get on with it.
So I expect everyone to vote for it.
There's nothing else on the table.
That's the whole decision, and it makes itself.
So anyone who objects is choosing disaster.
Given those options, my answer is clear.""")),
"circular": (_l("""
{Claim}, because {para}.
Why do I say {claim}? Because {para}.
{Claim}. The reason is that {para}.
{Para}, and that's why {claim}.
We know {claim}, since {para}.
I can prove that {claim}. You see, {para}.
{Para}. Therefore {claim}.
It's clear that {claim}, for the simple reason that {para}.
{Claim}. How do I know? {Para}.
Anyone can see {claim}, given that {para}.
{Para}, which shows that {claim}.
The best argument that {claim} is that {para}.
My reason for saying {claim}? {Para}.
Since {para}, it must be that {claim}.
{Claim}, and the proof is that {para}.
You ask for a reason why {claim}. Here it is: {para}."""), _l("""
I can't put it more clearly than that.
That's a solid reason.
So that's my argument.
I think that speaks for itself.
You can't argue with that.
It's as simple as that.
That should convince anyone.
So the case is made.
There's your evidence.
I don't know what more you'd need.
The logic is airtight.
That's really all there is to it.
And that's why I'm so sure.
So I've shown what I set out to show.
Follow that through and you'll agree.
I'd call that a complete answer.""")),
"popularity": (_l("""
Everyone I talk to agrees.
Nine out of ten people on the forum say the same.
Nobody disagrees with this any more.
Ask anyone in the street and they'll nod.
It's what most people think.
The post about it has four thousand likes.
Millions of people can't be wrong.
You'd struggle to find someone who thinks otherwise.
The whole room was nodding when I said it.
It's common knowledge.
Every comment under the video backed it.
All my friends are for it.
It's easily the most popular idea this year.
People everywhere are saying it.
The poll on my page was almost unanimous.
It's hard to find a single person against it."""), _l("""
So {claim}.
That's how I know {claim}.
That many people can't be mistaken: {claim}.
So it has to be true that {claim}.
Which proves that {claim}.
Clearly, then, {claim}.
With that much agreement, {claim}.
So we should all accept that {claim}.
What more do you need? {Claim}.
That settles it: {claim}.
Go with the crowd on this one. {Claim}.
When this many people believe it, it's right. {Claim}.
So don't be the odd one out: {claim}.
If it were wrong, people would have noticed. {Claim}.
There's your proof that {claim}.
You can't argue with numbers like that. {Claim}.""")),
"authority": (_l("""
I heard it from {star}.
{Star} said so in an interview.
Do you know who agrees with me? {Star}.
{Star} posted about this very thing.
Even {star} thinks so.
I read a piece by {star} about it.
{Star} has been saying it for years.
It was {star} who convinced me.
Last night {star} came out in favor.
No less a person than {star} supports this.
I take my lead from {star} on this.
There's a clip of {star} explaining why.
{Star} feels strongly about it.
You may have seen {star} talk about this.
Someone asked {star}, and the answer was yes.
This is straight from {star}."""), _l("""
So {claim}.
Someone that successful doesn't get things wrong. {Claim}.
That's good enough for me: {claim}.
So I think we can take it that {claim}.
Who are we to disagree? {Claim}.
You don't reach the top by being wrong. {Claim}.
So it's settled that {claim}.
I trust that judgment completely. {Claim}.
And so, {claim}.
With a name like that behind it, {claim}.
That's as good a source as you'll find. {Claim}.
I don't need any other evidence that {claim}.
Are you saying you know better? {Claim}.
So it must be right that {claim}.
A person like that would know. {Claim}.
Case closed, then: {claim}.""")),
"burden": (_l("""
Nobody has ever shown it would do any harm.
No one has proven me wrong.
I've yet to hear a single proof that it wouldn't work.
Show me the study that says it's a bad idea.
Can you prove it won't help? No.
I've asked for evidence against it and got none.
There's no proof that I'm mistaken.
You haven't disproved it.
Not one person could tell me for certain that it would fail.
I challenge anyone to prove otherwise.
Until today, nobody has refuted it.
I've looked, and there's nothing that rules it out.
If it were a bad idea, someone would have proved it by now.
You say you doubt it, but you can't prove it's wrong.
Where's your proof that it's a mistake?
Nothing has been found that shows it wouldn't work."""), _l("""
So {claim}.
That means {claim}.
So I'm right that {claim}.
Until someone does, {claim}.
So we can take it as true that {claim}.
Your silence says it all: {claim}.
Which tells me that {claim}.
Therefore {claim}.
So I'll go on saying it, because it's true: {claim}.
I win by default: {claim}.
And that's how we know {claim}.
So it's a fact that {claim}.
If you can't, then {claim}.
So there's only one thing left to believe: {claim}.
That makes it certain that {claim}.
So the answer is yes: {claim}.""")),
"posthoc": (_l("""
{A}. Straight afterwards, {b}.
{A}, and within days {b}.
First {a}. Then {b}.
Look at the order: {a}, and then {b}.
{B} right after {a}.
Not a week after {a}, {b}.
{A}. Next thing we knew, {b}.
It's all in the dates. {A}, and then {b}.
{B}. And what had just happened? {A}.
Before, nothing. Then {a}, and {b}.
{A} on the Monday. By the Friday, {b}.
Think back: {a}, and soon after that {b}.
{A}. What followed? {B}.
As soon as {a}, {b}.
You'll remember that {a}. Well, {b} just after that.
The timing is perfect: {a}, then {b}."""), _l("""
So the one caused the other.
Clearly the first thing did it.
That's all the proof I need of what caused it.
It can't be a coincidence, so that was the cause.
So now we know what was behind it.
You can't tell me that wasn't the reason.
So that's obviously what did it.
I think we can see what made the difference.
So the credit goes to the first one.
There's cause and effect for you.
Which shows exactly why it happened.
So if we want it again, we just repeat the first step.
So the explanation is staring us in the face.
That's what made it happen, no question.
It had never happened before, so that must be why.
So the first led to the second. It's obvious.""")),
"hasty": (_l("""
{Small}.
Let me tell you, {small}.
I know what I'm talking about: {small}.
I've seen it myself. {Small}.
Here's my evidence: {small}.
You want proof? {Small}.
True story: {small}.
Listen to this. {Small}.
I didn't believe it either, but {small}.
I've got first-hand experience: {small}.
It happened right in front of me. {Small}.
Take my word for it: {small}.
I've done my research. {Small}.
This is a fact: {small}.
Don't take it from the experts. {Small}.
I speak from experience: {small}."""), _l("""
So {sweep}.
That shows {sweep}.
That's how I know {sweep}.
Conclusion: {sweep}.
So I can tell you that {sweep}.
It just proves that {sweep}.
There you go: {sweep}.
So it's safe to say {sweep}.
After that, I know for a fact that {sweep}.
So don't tell me otherwise: {sweep}.
That's all I need to see. {Sweep}.
Which means {sweep}.
Once you've seen that, you know {sweep}.
So, as I've always said, {sweep}.
It stands to reason, then, that {sweep}.
I don't need to look any further: {sweep}.""")),
}

# same trigger words, no flaw.  Each is finished by ANSWER (a) or CASE (c); for (+) the lines are
# endings, and the opening is one of the flawed version's own.
TWINS = {
"strawman": ("a", _l("""
So {N}'s point is that {why}.
Let me check I've understood {N}: {claim}, and the reason is that {why}.
In other words, {N} believes {claim}.
What {N} is really saying is that {why}.
{N} wants us to accept that {claim}.
So the argument from {N} is this: {why}.
To be fair to {N}, the claim is only that {claim}.
Nobody is saying that {extreme}. The claim is just that {claim}.
Let's be clear about what {N} means: {claim}, no more than that.
It would be unfair to say that {N} thinks {extreme}. The real point is that {why}.
Correct me if I'm wrong, but {N} is saying that {claim}.
{N} hasn't asked for anything extreme. The claim is that {claim}.
Put as strongly as I can, the case {N} makes is that {why}.""")),
"adhominem": ("a", _l("""
{N} {trait}, but that's got nothing to do with it.
Yes, {N} {trait}. The idea should still be judged on its merits.
I don't care that {N} {trait}. I care whether it's true.
Someone will say that {N} {trait}. That's no argument either way.
{N} {trait}, and could still be right, so let's look at the reason.
Leave aside that {N} {trait}.
Whatever you think of {N}, the reason deserves an answer.
Forget who said it.
You might remember that {N} {trait}. It isn't relevant here.
I like {N} a lot, but this isn't about {N}.
Even someone who {trait} can be right.
I've had my differences with {N}. They've got no place here.
It makes no difference to the argument that {N} {trait}.""")),
"tuquoque": ("a", _l("""
{N} doesn't always do that either, but that doesn't make it wrong.
Maybe {N} should go first, but that's a separate matter.
I know {N} did the opposite last week. That doesn't decide anything.
{N} has changed sides on this, which is fine.
Whether {N} lives by it isn't the question.
It's tempting to say {N} is no better. Let's answer the point instead.
{N} broke that rule once. So have I. The rule could still be good.
We can leave out what {N} does at home.
People who don't follow their own advice can still give good advice.
Even if {N} never did it, it might be right.
I could point out that {N} broke that very rule. It wouldn't show a thing.
Nobody here is perfect, {N} included, so let's weigh the idea itself.
{N} argued against it last year. People change their minds, and that's allowed.""")),
"redherring": ("a", _l("""
It's true that {side}, but let's stay on the question.
{Side}, and we can talk about that later.
I could complain that {side}. That isn't what was asked, though.
Let's not get onto the fact that {side}.
We keep drifting to other things, so back to the point.
Yes, {side}. It has no bearing on this.
Someone's about to say that {side}. Let's finish this first.
That {side} is a matter for another day.
Let's talk about what matters here, which is the reason given.
I'll stick to the subject.
Somebody mentioned that {side}. Let's park that.
I won't bring up the fact that {side}, because it changes nothing.
One question at a time, and this one is about the reason {N} gave.""")),
"slope": ("a", _l("""
Some people will say that {slope}. I don't think so, and that isn't my objection.
I'm not worried that one step leads to ten.
This wouldn't be the start of anything terrible.
We could stop after the first step, so forget the horror stories.
It's easy to imagine that {slope}. There's no reason to expect it.
Saying yes to this doesn't mean saying yes to everything.
My objection isn't about where it might lead.
I'm not claiming the sky will fall.
Let's leave out wild predictions.
One change can be just one change. I'm asking about this one.
It may well stop right there, so let's talk about this step only.
I've heard it said that {slope}. That's a story, not a reason.
Never mind what might come next. Look at what's proposed.""")),
"dilemma": ("c", _l("""
There are more than two ways to handle this. For instance, {middle}. I still prefer the full version.
Saying no wouldn't be the end of the world.
It isn't a choice between this and disaster.
I know {middle}, and that would be better than nothing.
We could do nothing, do a little, or do this.
I can think of at least three options, and this is the one I like.
Nobody's saying it's this or ruin.
Another option is that {middle}. I'd take that too.
Plenty of other fixes are possible.
You could oppose this and still care about the problem.
We could also wait a year. I just don't think we should.
It's one answer among several, and I think it's the best of them.
If this is turned down, we'll find something else. I'd still rather do it.""")),
"circular": ("c", _l("""
I think {claim}, and I don't expect you to take it on trust.
{Claim}. Saying it twice wouldn't make it true, so here's a reason.
I could just repeat that {claim}, but you'd want more than that.
Why do I say {claim}?
My conclusion is that {claim}, and it rests on something separate.
{Claim}. What's my reason?
I say {claim}. You're right to ask why.
That {claim} is what I have to show, not what I can assume.
You ask for a reason why {claim}.
Here's the argument that {claim}.
Let me give you something other than the claim itself. {Claim}, and here's what it rests on.
It would be cheating to say that {claim} because it's right. So, a reason.
I believe {claim}. Belief isn't an argument, though.""")),
"popularity": ("c", _l("""
Plenty of people agree, though that isn't why I do.
It's a popular idea, but popular ideas can be wrong.
Never mind how many people like it.
The poll was close to unanimous. That doesn't prove anything, so look at the reason.
Most people think {claim}. They could be mistaken, so let's check.
I'd believe it even if nobody else did.
Millions of people can be wrong, so don't count heads.
Everyone I talk to agrees, but I'd rather give you a reason.
It doesn't matter that the crowd is on my side.
Whether it's popular is beside the point.
The post about it has four thousand likes, which tells you nothing about whether it's right.
Suppose everybody hated the idea. I'd still say {claim}.
I don't know what most people think about this, and it wouldn't matter.""")),
"authority": ("c", _l("""
{Star} agrees with me, for what that's worth, which isn't much.
I don't care what {star} thinks about it.
Forget the famous names.
{Star} said so too, but knows no more about it than we do.
You might have heard {star} on this. Ignore that.
I could quote {star}. It wouldn't prove a thing.
No celebrity is needed to see this.
Whether {star} likes it is neither here nor there.
I'm not asking you to trust anybody.
Don't believe it because {star} does.
Being famous doesn't make {star} an expert on this.
If {star} said the opposite tomorrow, nothing would change.
You don't need {star} to tell you, and neither do I.""")),
"burden": ("c", _l("""
It's my job to show this, not yours to disprove it.
Nobody has proven me wrong, but that isn't enough. I owe you a reason.
I can't just say that no one has refuted it.
You don't have to prove anything here. I do.
The fact that nobody has disproved it doesn't make it so.
There's no proof against it, and that alone would be a poor argument.
You're entitled to doubt it until I give you a reason.
I'm the one making the claim, so here's my support.
It isn't up to you to show it would fail.
I won't ask you to prove a negative.
Of course nobody has shown it would fail. Nobody has tried to. So let me do my part.
Don't take my side just because you can't refute me.
Whoever makes the claim should back it up. That's me, so here goes.""")),
"posthoc": ("+", _l("""
That alone proves nothing. But {proof}, so it probably was the cause.
We then tested it properly: {proof}. That points to a real effect.
It might have been chance, except that {proof}.
But {other}, so we can't say yet what did it.
Then again, {other}. The timing doesn't tell us which it was.
I was going to call that the reason, but {other}, so I'm not sure any more.
There's decent evidence that one led to the other: {proof}.
The order isn't what convinces me. What does is that {proof}.
Tempting, but {other}, so it could have been that instead.
People say the one caused the other, and they may be right: {proof}.
Remember, though, that {other}. Until we separate the two, I'd hold off on naming a cause.
On top of that, {proof}. That makes coincidence unlikely.
So did the first cause the second? I'd want to rule something out, because {other}.
That could be a coincidence, so here's something stronger: {proof}.
Before anyone takes the credit, note that {other}.
One thing following another isn't enough for me. But {proof}, and that is.""")),
"hasty": ("+", _l("""
That's one story, so I went looking for more: {big}. It seems that {careful}.
I wouldn't draw anything from that on its own.
But that's hardly a fair sample, so I can't say whether {sweep}.
Going by the numbers, {big}. The numbers are what make me think {careful}.
It would be silly to conclude from that that {sweep}.
That proves very little. But {big}, so I do think {careful}.
One case can't tell us much, so I'll wait for better figures.
It made me curious, so I checked: {big}. So it's fair to say {careful}.
Could be a fluke. I'd need far more than that before saying {sweep}.
By itself that means nothing. What does mean something is this: {big}. So {careful}.
That's how I got interested, not how I decided. What decided it is that {big}. I'd say {careful}.
I know better than to judge by that. I'll keep an open mind.
And it isn't only me: {big}. That suggests {careful}.
That doesn't show that {sweep}. It's just what happened once.
Luckily there's better evidence: {big}. So I think {careful}, and no more than that.
Others may have had a different experience, so I'm not claiming that {sweep}.""")),
}

# ---- hidden assumptions
ASSUME_FRAMES = _l("""
{Claim}, because {why}.
{Why}. So {claim}.
Since {why}, {claim}.
{Why}, which is why {claim}.
{Claim}. The reason is simply that {why}.
Given that {why}, it makes sense that {claim}.
{Claim}, seeing that {why}.
{Why}. It follows that {claim}.
My reason for saying {claim} is that {why}.
{Why}. For that reason, {claim}.
Because {why}, {claim}.
The fact that {why} shows that {claim}.""")
CAUSE_FRAMES = _l("""
{A}, and then {b}. So the first caused the second.
{B} once {a}, so that must have been the reason.
Since {b} just after {a}, the one led to the other.
{A}. After that, {b}. The first explains the second.
{B}. It's because {a}.
We know why {b}: {a}.
{A}, which is what made the difference, because {b} soon after.
It worked: {a}, and {b}.
{B}, thanks to the fact that {a}.
{A}. The result was that {b}.""")
GEN_FRAMES = _l("""
{Small}, so {sweep}.
{Sweep}. After all, {small}.
{Small}. It follows that {sweep}.
Because {small}, I'm sure that {sweep}.
{Sweep}, judging by the fact that {small}.
I can tell that {sweep}, since {small}.
{Small}, which goes to show that {sweep}.
{Small}. From that I conclude that {sweep}.
Seeing that {small}, {sweep}.
My reason for thinking {sweep} is that {small}.""")
GAP_FRAMES = _l("""
{X}, so {y}.
{Y}, because {x}.
Since {x}, {y}.
{X}. Therefore {y}.
{X}, and that's how I know {y}.
Given that {x}, {y}.
{Y}. After all, {x}.
{X}. It follows that {y}.
{X}, which means {y}.
I can tell that {y}, since {x}.
{X}. So of course {y}.
Seeing that {x}, we can conclude that {y}.""")
CAUSE_NEEDS = _l("""
Nothing else that changed around then is the reason {b}
It wasn't some other change at the time that explains why {b}
There isn't a better explanation for why {b}""")
GEN_NEEDS = _l("""
What was seen there is typical of the rest
Those cases aren't unusual ones
The rest would look much the same""")
CAUSE_EXTRA = _l("""
That's the only thing that could ever have this result
It would work the same way for everybody, every time
It was done on purpose to get this result
Everyone expected it to have this result
The result will last for ever
No one had ever tried it before""")
GEN_EXTRA = _l("""
Nobody has ever seen a different result
Most people already believe the conclusion
Someone has kept a written record of it
It has been this way for many years
The cause of it is well understood
Nobody would want it to be false""")
TOPIC_EXTRA = _l("""
Almost everyone already agrees that {claim}
Nothing else could ever be a reason to think {claim}
Nobody has anything to say against it
The same thing has worked perfectly everywhere else
It would cost nothing at all
It would solve every problem they have""")

# ---- dropped points: replies that answer a reason without naming who made it
REPLIES = _l("""
On one of those: {rebut}.
I can answer one straight away. {Rebut}.
{Rebut}, so that one's dealt with.
One of them I checked, and {rebut}.
Then there's the fact that {rebut}.
As for another, {rebut}.
Don't forget that {rebut}.
{Rebut}. That covers one more.
I'd also say that {rebut}.
Someone should have mentioned that {rebut}.
Next: {rebut}.
And one of those reasons is out of date, because {rebut}.
Moving on, {rebut}.
I'm told that {rebut}.
Another one's easy: {rebut}.
Besides, {rebut}.""")
