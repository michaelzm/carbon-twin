# The research behind Carbon Twin

What a digital copy of one person needs, what others have found out, what I measured, and what did not work. Everything here was tested on strangers from public
data; for the second part one person let me use their own messages. The scripts for the tables are in [`tools/`](../tools), the numbers behind the pictures in [`measured.json`](measured.json).

## The question

Most "digital twins" are a description: a model reads some messages, writes a profile, and the profile goes into the prompt. Studies of such twins keep finding
the same three things:

- **They are stereotypes.** In a [mega-study of digital twins](https://arxiv.org/abs/2509.19088) the answers of the twins correlated with those of their own person
  at only about .20. They were more alike than the people they copied.
- **Raw messages know more than a summary of them.** [UserRepGen](https://arxiv.org/abs/2610.22518) identifies people better from their texts than from a written profile, and
  in [Adaptive Digital Twins](https://arxiv.org/abs/2612.16747) the growing memory did most of the work and rewriting the profile little.
- **Relevant beats recent.** [MIRROR](https://arxiv.org/abs/2610.09795) finds that messages which fit the situation help more than the latest ones.

None of the papers I found answers what matters for a twin that lives with you: **how does the copy of one person grow with every message, over thousands of them, and in more
than one language?** So I measured that.

## The parts, and where they come from

| Part | The idea | From |
|---|---|---|
| [`voice.py`](../voice.py), the counter | The likelihood that this person uses a piece of language, divided by the likelihood that anybody does | Forensic linguistics: [LambdaG](https://arxiv.org/abs/2403.08462), "grammar as a behavioural biometric" |
| `voice.py`, `manner` | Blank out the words of the subject, keep how it is said | [Text distortion](https://aclanthology.org/E17-1107/) (Stamatatos) |
| `voice.py`, the learner | Online logistic regression with hashed features and Adagrad: one small step per message, no training run | Large-scale click prediction, ten years of industry practice |
| [`moves.py`](../moves.py) | Things people do in a message (joke, order, thank, ask why, contradict, ...), counted and compared with a norm | Conversation analysis, speech act theory and appraisal theory for the list, psychological testing for the norm |
| [`habits.py`](../habits.py), frames | People recycle sentences with open slots ("was the * * ?") and fill them anew | Usage-based linguistics, the "traceback" studies (Lieven, Dąbrowska, Hartmann, Koch) |
| `habits.py`, manner or subject | Words of manner are spread evenly over the days, words of a subject come in bursts | Dispersion measures in corpus linguistics |
| [`moments.py`](../moments.py) | For every message, look up the past situations that are most alike and most telling | Retrieval; the "telling" part is the voice |
| [`learn.py`](../learn.py), sealed predictions | Write down what the person will bring up, open the envelope later | Predict and compare, as in [2612.16747](https://arxiv.org/abs/2612.16747), but on what really happens |

## How it was tested

**People.** Strangers with long histories in public data: writers from [WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) (people writing to an assistant) and the
public [Ubuntu chat logs](https://irclogs.ubuntu.com) (people writing to each other), English and German. Every second person was set aside at the start and only used for the final numbers.

**The line-up.** Ten messages: the next one the person really wrote, and nine that other people wrote in a very similar moment. Which one is it? Guessing finds it in 10% of cases. The similar moment matters:
against random messages everything looks good, because the subject gives it away.

**Two traps I fell into**, so that you do not have to:

1. The strangers a classifier learns from must not turn up in the line-up. Not even other messages by the same strangers: that alone was worth 6 to 9 points.
2. A profile that finds its person is not yet a profile of how they think. With the move tables shuffled, so that they measured nothing in particular, people were found almost as often (.85 instead of .93). What counts is
   whether the measurement is right, and that is a separate test (below).

## Result 1: it grows with every message

How often it finds the person's message, on 63 people who were never used before:

| Messages learned | 10 | 30 | 100 | 300 | 1,000 | 3,000 |
|---|---|---|---|---|---|---|
| Writing to an assistant, English (24 people) | .50 | .61 | .71 | .76 | (.80) | |
| Writing to an assistant, German (7) | .44 | .56 | .63 | (.60) | | |
| In a chat room, English (18) | .35 | .46 | .55 | .64 | .71 | .74 |
| In a chat room, German (14) | .27 | .42 | .51 | .61 | .67 | .70 |

In brackets: fewer than four people had that many; at 3,000 there are still five and four, at 100 in German four. For the two with 10,000 messages it was .80 and .90.

### Which algorithm?

All of them got the same messages of the person, the same 1,000 strangers to learn against and the same line-ups (27 people for trying out, mean of the three groups that have long histories):

| Messages learned | 100 | 300 | 1,000 | Learning one more message |
|---|---|---|---|---|
| Random forest | .52 | .59 | .66 | train again |
| XGBoost | .54 | .61 | .69 | train again |
| Logistic regression | .60 | .67 | .73 | train again |
| Support vector machine | .61 | .68 | .74 | train again |
| Counting against the crowd | .59 | .66 | .71 | add to a table |
| Online learner (logistic regression, every message seen once) | .58 | .68 | .75 | one step |
| Counting + support vector machine | .63 | .69 | .76 | train again |
| All six together | .64 | .68 | .75 | train again |
| **Counting + online learner: this is what ships** | **.62** | **.69** | **.75** | **add to a table, one step** |

Two learners that make different mistakes are better than one: the counter is good from the start, the online learner overtakes it after about 300 messages. Trees are the weakest here, because hundreds of small hints
have to be added up and a tree only looks at a few. And the pair that never trains again is as good as anything that does.

A step costs the same for the tenth message and the ten thousandth, about 2 milliseconds of plain Python. Twenty thousand messages are learned in less than a minute.

### Smaller findings

- **Subject or manner?** With everything but the 500 most common words blanked out it recognises people as well as before. It is not the topics.
- **People change slowly.** Messages from long ago still help. The weights fade by half in 700 messages: that costs nothing when nothing changes, and helps when something does.
- **The crowd has to be the right one.** Compared with people who write in another kind of place, everybody looks special: .33 instead of .61. The tables that ship are half chats with assistants, half chats between people.
- **It needs real strangers.** Learning against messages drawn at random from the crowd's frequencies does not work, it was no better than counting: the pieces of a real message belong together.

## Result 2: what somebody does can be counted

A language model asked to describe a person writes a horoscope. In a test with four real reactions, one of them the person's, its rules picked the right one in .47 of cases, and *another person's* rules in .44. Thirty raw messages
reached .63 (another person's: .51). So Carbon Twin does not let a model describe anybody.

Instead a model marked 21,558 messages of strangers with fifty moves, once. Look-up tables learned to do the same. Do they measure the right thing? For people they had never seen, the
share of messages with a move was compared with the model's own count, only within the same kind of chat. A move that did not reach a correlation of .4 was thrown out: 31 are left in English, 35 in German.

| English | r | | r | | r |
|---|---|---|---|---|---|
| plays with what-ifs | .96 | asks for opinions | .81 | asks why | .74 |
| asks politely | .85 | compares | .80 | wants it shorter | .74 |
| is curious | .84 | asks for facts | .79 | agrees | .73 |
| reports | .83 | jokes | .46 | contradicts | .47 |

Thrown out, among others: doubts (.16), complains (.19), minds money (.06), insists on precision (.07). They may well say a lot about a person, but these tables cannot see them.

The norm: 4,340 people in English, 625 in German, half of them from each kind of place. A profile only names what is clearly off the norm.

## Result 3: what a model needs to read to act like somebody

The hardest question: does the twin *do* what the person does, not only sound like them? The twin wrote the next message in 24 moments it had never seen. A model then marked only what each message does (from a list of 50 moves, nothing about words), and
from these marks alone the right person had to be found among ten. Ten people each, used for trying out:

| What the model reads | English: found | English: rates match (r) | English: off by | German: found | German: rates match (r) | German: off by |
|---|---|---|---|---|---|---|
| nothing about the person | .40 | .32 | .87 | .10 | .09 | 2.26 |
| moments that fit | .60 | .67 | .84 | .40 | .27 | .94 |
| the counted profile | .70 | .60 | 1.67 | .20 | .25 | 1.54 |
| both, "jokes 7 times as often as others" | .60 | .71 | 1.01 | .50 | .27 | 1.38 |
| **both, "jokes in 14 of 100 messages, others 2"** | **.70** | **.71** | **.80** | **.40** | **.33** | **1.23** |
| *the person's own next messages* | *.80* | *.52* | *.74* | *.30* | *.28* | *.69* |

("Off by" is the summed distance between how often the group of twins and the group of real people do each thing; smaller is better. Ten people are few: differences of .1 or .2 in "found" can be chance.)

Three things follow, and they are how the card is built:

- **Real moments are worth more than any description**, and a counted profile adds to them.
- **"Seven times as often" makes a caricature.** The model hears "always". "In 14 of 100 messages" is the same number and it behaves.
- **Now and then has to stay now and then.** For every reply, dice decide which habit gets a chance, going by how often the person really shows it.

### The final check

The same with people who were set aside at the start, once, after everything was decided. First what the twins do (30 people, ten per group; the person's own row rests on 12 messages each, because the other 12 belong to the reference):

| | Better than ... of the others | Rates match (r) | Off by |
|---|---|---|---|
| | English assistant · English chat · German chat | | |
| nothing about the person | .88 · .61 · .51 | .35 · -.09 · -.12 | .92 · 1.90 · 2.06 |
| **the twin** | **.97 · .72 · .67** | **.58 · .22 · .28** | **.80 · .97 · 1.15** |
| *the person's own next messages* | *.87 · .66 · .74* | *.49 · .12 · .31* | *.63 · .59 · .79* |

Picking exactly the right one of ten is too noisy with 24 messages to say much: .33 without a twin, .40 with it, .37 for the person's own messages.

Then its real job: twelve questions with given facts, answered for 31 people by the plugin exactly as it ships.

| | English chat | German chat | English assistant | German assistant |
|---|---|---|---|---|
| Facts missing without a twin | 11 of 272 | 12 of 272 | 10 of 272 | 10 of 238 |
| **Facts missing with it** | **2 of 272** | **6 of 272** | **2 of 272** | **3 of 238** |
| Own twin sounds most like them, without (chance .13 to .14) | .16 | .16 | .13 | .16 |
| **... with it** | **.48** | **.39** | **.32** | **.28** |
| **... better than this share of the other twins** | **.81** | **.74** | **.72** | **.65** |
| **Blind reader picks the right one of two** (chance .50) | **.70** | **.57** | **.63** | **.56** |

"Sounds" is the mean of two judges that learned only from messages the twin never saw. The blind reader is a language model with 40 real messages of the person; it was right more often than not for 20 of the 31.

This second table was measured twice. In the first run 34 facts were missing, and a look at the *other* half of the people showed why: an answer said "take the bigger one, it is only five more" and left out the two prices. The card now also asks for the facts a verdict rests on. The rest of the first run was about the same (.36 instead of .37 sounds most like them, blind reader .61 instead of .62).

## Better than the version before?

0.3.1 worked differently: a language model wrote rules about the person, and bets on their next messages decided which rules stayed. Both versions got the same people from the half for trying out. 0.3.1 learned from their last 152 messages, in six rounds with the model. 1.0.0 learned from everything they had written.

| | 0.3.1 | 1.0.0 | *without a twin* |
|---|---|---|---|
| Acts like them, English assistant: better than ... of the others · rates match (r) · off by | .91 · .50 · 1.45 | **.93 · .71 · .80** | *.79 · .32 · .87* |
| Acts like them, German chat | .77 · .38 · 1.32 | .72 · .33 · 1.23 | *.39 · .14 · 2.28* |
| Own twin sounds most like them (chance .13), English · German assistant | .32 · .22 | .36 · .25 | *.09 · .10* |
| Facts missing, of 544 | 7 | 10 | *27* |

So in English it acts more like the person, in German chat it is a tie, and for the sound of a single answer the difference is small enough to be chance. What 1.0.0 adds is that it learns from every message without a model, and keeps getting better with thousands of them.

## Result 4: things they have never said

A twin that only repeats is a parrot. So: subjects somebody returns to, times the sentence frames they recycle, and look for the pairs that never met. A model turns these into messages. From the past of 21 strangers, eight ideas each:

| | English (14 people) | German (7 people) |
|---|---|---|
| closest to the right person's real future, not to somebody else's | .93 (chance .07) | .57 (chance .14) |
| makes sense on its own, judged by a model | .71 | .96 |
| exactly what they brought up in one of their next 24 messages | .01 | .08 |
| the same for another person's future | .00 | .00 |

So it is good at *what kind of thing* somebody comes up with, and nobody should expect it to know *the* next thing. That is why the sealed predictions are a game and not a promise.

## What did not work

| Idea | What happened |
|---|---|
| Embeddings for finding similar moments | No better than an index of words (.274 and .271), and it would need a second model |
| Letting a model write rules about a person | They fit other people almost as well |
| Predicting the exact next message | Nothing I tried helped |
| Random forest, XGBoost | Weaker than adding up small hints, and trained anew for every message |
| Two memories, a fast and a slow one | No gain over one that fades slowly |
| A model proposes twice as many ideas, the counts choose | Fewer of the chosen ones made sense (German .82 instead of .96) |
| Measuring "likeness" by the middle of eight test moments | Jumped between -150% and 180%. The mean is steady |

# Part two: the pen

Part one is about *what* somebody would say. It left one thing open, and it was the thing everybody notices first: the replies still read like an assistant with a costume on.
One neat paragraph, in good order, with a slang word stuck in. So the second half of the work had one question: **given what the reply says, how would this person have typed it?**

## How it was tested

**The task.** Take a message somebody really wrote. Have a model put it into the words of an assistant. Give that version to the pen, and compare what comes out with what the person really wrote. The pen never sees
the original. This way *what* is said stays the same, and only *how* is measured.

**The people.**
- Strangers: public replies on Bluesky from 2025 and 2026, German and English. People who had said that they don't want to be used for AI, or to be shown to logged-in users only, were left out. A third group of them was set aside on the first day and used
  once, for the table at the end.
- One person who let me use their own chat messages, several thousand of them, for finding out what a long history is worth. Their messages stayed on their machine and nobody read them: the tests printed only numbers. Nothing learned from them is in this repository.

**The measures.**
- *Told apart*: a classifier learns from other people which of two texts was written by a person. 50% means it cannot tell. Lower is better.
- *One of ten*: a style model decides whose message it is, out of ten people. Real messages set the upper limit.
- *Changes*: which words did the person change compared with the assistant's version, and does the pen change the same ones? (F1, on 120 messages that had been kept back.)
- *Sense*: a model reads one text at a time. Does it make sense, does it say the same?

The last one came late, and it should have been the first. For half a day the small model of my own looked like the winner, because every measure of style loved it. Then somebody read its sentences.

## First lesson: human and personal are two things

German, 40 strangers, 8 messages each:

| | Told apart from real messages | Recognised as this person, from 5 messages | Makes sense |
|---|---|---|---|
| The assistant's own words | .96 | .35 | 1.00 |
| Rules against AI language | .94 to .96 | .25 to .27 | |
| Examples of the *wrong* person | .60 | .35 | |
| 12 examples of the right person | .75 | .72 | .92 |
| Style sheet, 40 messages and 12 examples | .78 | .80 | .92 |
| A small model trained to write like people | .66 to .77 | .67 to .77 | .62 |
| *Real messages* | *.50* | *.81* | *.91* |

(The rows with rules and the wrong person are from a first round with 20 people.) Examples of anybody make a text more human. Only examples of the right person make it *theirs*. And no description comes close to examples.

## Second lesson: nobody is typical all the time

Three attempts to push harder all ended in a caricature:

- Taking the draft that is most typical of the person: recognised in 74% of cases, their real messages only in 49%, and half as long.
- A second session that criticises the first draft: recognised more easily, told apart more easily (.77 → .83).
- "Seven times as often as others" instead of "in 14 of 100 messages", from part one.

## Third lesson: the matrix

The idea is as old as search engines: number all words, make a row of ones and zeros for every message, and let a multiplication find the rows that share words with a new one. It was tried in every role. On one person's kept-back messages:

| The matrix as ... | Result | Compared with |
|---|---|---|
| a list of words the person uses around such messages, put into the prompt | 34.0 | 36.8 without the list |
| the only source, without examples | 29.0 | 36.8 |
| the judge that picks one of the drafts | 31.4 | 35.3 for any draft that passes the checks |
| **the finder of the examples** | **35.2** | **26.8 with fixed examples** (+8.4, 95% interval 1.7 to 15.4) |

Refinements that did not help: learned weights (logistic regression 21.4%, boosted trees 22.1%, by hand 22.0% of the person's own words among twelve suggestions), relatives of relatives with damping, which is PageRank (21.3 to 22.0%), word stems (+0.3),
pieces of long words (+0.5), the form of the sentence (−0.5), counting newer messages more (−0.4), more variety among the examples (+0.5). All of these are within chance. What does count: rare words more than common ones, long messages a little less, and a similar length.

More messages help for a long time. Twelve examples contain 31% of the words the person will use if they come from 100 earlier messages, 33% from 1,000, 36% from 3,000 and 37% from 8,000.

## Fourth lesson: let the drafts vote

Six drafts are written in one call. Which one? On 114 kept-back messages:

| | Changes like the person's | Closeness (chrF) | Keeps the meaning |
|---|---|---|---|
| Any draft | 35.3 | 68.0 | 75% |
| **The one the others agree with most** | **41.3** (+6.0, 2.2 to 10.1) | **72.9** | **84%** |
| The odd one out | 29.6 | 60.7 | 58% |

Machine translation knows this as minimum Bayes risk decoding. A mistake is usually made once, a good solution is found several times. The vote alone makes texts a little tame, so each word that is the person's and not the assistant's counts extra, and so
does a usual length and number of messages. With that the replies contain as many own words as the real messages (1.46 and 1.47).

Everything together, with the code that ships: **38.6** against 26.8 with fixed examples and a draft picked by length (+11.8, 4.6 to 19.5).

## Fifth lesson: check one at a time

170 made-up cases, written by one AI reader (Claude) and labelled again by a second one that did not see the first one's labels (they agreed on all). How many good drafts pass, how many wrong ones slip through?

| | German: good / wrong pass | English: good / wrong pass |
|---|---|---|
| Strict code: every name, number and "not" has to be there | 51% / 2% | 68% / not counted |
| **Code for numbers, times and links, and the model for the rest, one draft at a time** | **82% / 2%** | **74% / 3%** |

All six drafts in one question was twice as careless: "you can use the milk as long as it doesn't smell sour" came out as "nah, doesn't smell sour", and passed.

## Sixth lesson: read it

None of the numbers above found these. Reading the answers to everyday messages did:

- Every fourth German reply came back in the assistant's words. The cause was one line of code that threw away drafts with more than six short messages, so it hit the long replies. Now the shortest neighbours are merged, and a long reply that fails gets a second try in two halves: 109 of 110 are said again.
- A mail to a landlord was cut into chat messages, and a "However" had become a "But". Mails, messages for somebody else and longer quotations are now left alone, letter for letter.
- People who write proper sentences were made sloppier than they are, because all pairs in which the assistant would have said exactly the same had been thrown away as useless. They are 30% of the German pairs, and for one person 73%.

- The most embarrassing one came last. "Turn on the heating please" was answered with "Splendid, thank you." The agent had taken the old messages it was given for the chat and replied *as* the person instead of *to* them. On 96 everyday messages, with a model that answers without thinking first:

| What the agent reads before it answers | Fine | Repeats an old message of the person |
|---|---|---|
| Nothing about the person | 92% | 2 |
| How they think, and eight old messages | 89% | 7 |
| How they think, no old messages | 88% | 0 |
| **How they think, at most three old messages marked as background, and a last line that says whose assistant it is** | **97%** | **1** |

With a model that thinks first the difference is much smaller. The five people are made up, and a language model did the marking.

## Seventh lesson: the agent copies itself

This one only showed in everyday use, after the release. A reply goes out as several messages, but Hermes stores what a plugin returns, and that is only the last of them. An agent reads the whole chat before every answer. It found nothing but one-liners from itself there and went on like that: it checked everything it was asked to check, and then named a single result.

A made-up chat shows it. Six rounds of searching with five results each that all fit. The model, the question and the results are the same every time, only the agent's earlier replies differ. Does the next reply name all five?

| What the agent sees of its earlier replies | All five named |
|---|---|
| The whole replies | 6 of 6 |
| Only the last message of each | 1 of 6 |
| Only the last message, and a line that says how the reply really went out | 0 of 6 |
| Put together again | 5 of 6 |
| Put together again, but two of them really had been one line | 3 of 6 |
| **The same, and the agent is told that its replies are reworded and split** | **5 of 6** |
| The same, and the order to always write in full, with every result | 6 of 6 |

The order in the last row was thrown out all the same. When the person only said that they were tired today, the agent answered with 72 words instead of 20 and listed all its results again. The plain information costs next to nothing there: 25 words.

So the plugin does two things now: it puts the replies together again, and it tells the agent what happens to them. Six runs each, and four for the small talk, are enough for differences of this size, not for small ones.

## The final exam

30 German and 30 English strangers from the third group, 465 replies, run once with the code that ships. Each twin knew 64 older messages. German / English:

| | The assistant's words | The twin's | The person's own |
|---|---|---|---|
| Found out next to the real message, detector on words | 78% / 78% | **60% / 59%** | 50% = cannot tell |
| ... 95% interval | 73% to 82% / 72% to 83% | 53% to 65% / 52% to 66% | |
| A tougher detector on style, area under the curve | 0.783 / 0.834 | **0.593 / 0.603** | .5 = cannot tell |
| ... 95% interval | 0.73 to 0.84 / 0.78 to 0.89 | 0.56 to 0.62 / 0.56 to 0.64 | |
| Whose is it, out of ten people? One reply | 31% / 41% | 46% / 53% | 50% / 56% |
| ... eight replies | 47% / 66% | **83% / 88%** | 90% / 90% |
| ... eight replies, a second judge that counts word pieces | 69% / 81% | 88% / 85% | 97% / 93% |
| Exactly the assistant's words | | 18% / 9% | 26% / 25% |
| Makes sense | | 100% / 99% | 95% / 97% |
| Says the same | | 100% / 100% | 97% / 98% |
| Words per message | 13.5 / 19.7 | 13.6 / 18.9 | 13.3 / 18.9 |

So the twin closes most of the gap, and not all of it. The detectors still notice something: on words in six of ten cases, where five would be guessing. Two differences can be seen in the table itself. Every fourth real message is
exactly what an assistant would have written, and the twin leaves too few of those alone. And real messages make a little *less* sense to a stranger, because they lean on what both sides know. "Makes sense" and "says the same" are
the verdict of the language model that also writes, asked anew, so they are not independent.

## Everything that was tried

94 experiments were logged on the day of the pen, those above and these. "Told apart" and "one of ten" as above.

"Loss" is the surprise per word piece at what 40 unseen people really wrote, lower is better. Where three numbers are given: told apart · one of ten from one message · from five.

| Writing | Result | Compared with |
|---|---|---|
| Prompt "write like a human", humanizer rules | .96 · .20 · .25 | no rules .93 · .24 · .35 |
| "Write like this person" and 12 messages | .65 · .38 · .61 | the same |
| 12 pairs, continued like a chat log | .63 · .38 · .67 | the same |
| ... only 4 pairs | .68 · .38 · .58 | 12 pairs |
| ... pairs of the wrong person | .60 · .22 · .35 | 12 pairs of the right one |
| 12 pairs as chat turns | .77 · .36 · .63 | as a chat log |
| Notes only at the end of the log | .70 · .41 · .58 | as a chat log |
| Style sheet, 40 messages, 12 examples | .78 · .50 · .80 | 12 pairs .75 · .43 · .72 (40 people) |
| ... and a second session that criticises it | .83 · .54 · .79 | without it .77 · .49 · .77 (31 people) |
| Six drafts in one call | 85% keep the meaning | six calls 83%, plain text instead of JSON 81% |
| A list of fitting words in the prompt | 34.0 of the changes right | without 36.8, with the commonest words 36.4 |

| A small writer of its own | Result | Compared with |
|---|---|---|
| 0.6B model, untrained, 10 examples | .82 · .36 · .56 | 12 pairs .75 · .43 · .72 |
| 1.7B model, untrained, 10 examples | .76 · .37 · .61 | the same |
| 0.6B, 18 minutes of training | .77 · .46 · .67 | the same |
| ... one of 16 drafts, drawn by length | .71 · .47 · .72 | one draft |
| ... drawn by what is typical of the person | .70 · .51 · .74 | drawn by length |
| ... its text through the writer once more | .79 · .44 · .74 | one pass |
| ... with 200 more seconds of training on clean pairs | .68 · .46 · .75 | before |
| ... with an ear for the person and drawn by length | .66 · .46 · .77 | the best one, by these numbers |
| ... nothing cut off when a word is drawn | .81 · .42 · .63, numbers get lost | cut at 95% |
| ... writing on top of the strongest prompt | .75 · .48 · .78 | the prompt alone .78 · .50 · .80 |
| **Does it make sense?** | **62%** | **real messages 91%, 12 pairs 92%** |

| Strangers who write like you | Result | Compared with |
|---|---|---|
| Eight nearest strangers in front of the writer | loss 2.523 | random strangers 2.520, none 2.518 |
| ... when only 4 own messages are known | loss 2.580 | none 2.565, random 2.589 |
| ... when nothing is known | loss 2.604 | none 2.598, random 2.634 |
| Neighbours as an extra layer of word statistics | 2.73 bits per letter | own messages alone 2.70 |
| Everybody, but look-alikes count more | 2.87 | everybody the same 2.75 |

| Rebuilding a text | Result | Compared with |
|---|---|---|
| Weaving 16 drafts into one, shortest path through a net of words | .71 · .44 · .73, a third of the facts lost | choosing one .66 · .46 · .77 |
| Swapping single words | room for 0.2 to 0.3 words per message | |
| Phrase table, 8 suggestions | 0.65 right | the 8 commonest words 0.53 |

| Finding examples | Result | Compared with |
|---|---|---|
| Matrix | 37.4% of the person's words in 12 examples | embeddings 37.0%, both 37.8%, only a similar length 29.9% |
| Matrix, 6 found and 12 fixed | 35.2 of the changes right | 18 fixed 26.8 |
| 12 found and 6 fixed · 18 found | 33.6 · 32.3 | 6 and 12: 33.9. A tie; with 12 and 6 more replies pass the checks |
| Stems · pieces of long words · form of the sentence | 23.3% · 23.8% · 22.8% | whole words 23.3% (6 examples, newest messages) |
| Newer ones count more · more variety | 22.9% · 23.8% | the same |
| 4, 16, 24, 40 own messages in front of the writer | loss 2.565, 2.518, 2.504, 2.498 | none 2.598 |

| The matrix as a source of words | Result | Compared with |
|---|---|---|
| Words of the 50 best matches, counted | 17.6% of the changed words among 12 | always the commonest changes 18.2% |
| ... weighted by the match, only words the person changed | 22.0% | the same |
| ... weights learned by logistic regression · boosted trees | 21.4% · 22.1% | by hand 22.0% |
| ... relatives of relatives, 2 to 4 levels, damped (PageRank) | 21.3 to 22.0% | one level 22.0% |

| Choosing and checking | Result | Compared with |
|---|---|---|
| The most typical of 16 drafts | recognised in 74% | real messages 49%, half as long |
| The matrix as a judge | 31.4 | any valid draft 35.3 |
| An ear for the person as a judge | 34.9 | the same |
| Drawn by length and number of messages | 36.2 | the same |
| **The vote** | **41.3** | the same |
| 2 · 3 · 4 · 5 drafts | 33.0 · 37.1 · 36.3 · 38.2 | 6 drafts 39.3 |
| The person's usual distance from the assistant's wording | closeness 69.9 | without 71.2 |
| Strict code as the only check | 51% of the good drafts pass | code and model 82% |
| Checking all drafts in one question | reversed conditions slip through | one at a time |

| What the agent reads (96 everyday messages) | Fine | Compared with |
|---|---|---|
| Eight old messages of the person, "take over the attitude" | 89%, 7 repeat one of them | no twin 92%, 2 |
| No old messages, only how they think | 88%, none | the same |
| **Three at most, as background, and whose assistant it is** | **97%, 1** | the same |
| That last line in the mode without the pen | 82% | without the line 90% |

## Limits

- The strangers write to assistants and in chat rooms about computers more than about life. Your chats are different, which is why `/twin` tests itself on you.
- Up to 24 people per group are enough to see a rise from .3 to .7, not a difference of .02.
- The marks for "what a message does" come from one language model, Muse Glimmer 1.5. They are its opinion.
- The pen was tested on messages that a model had put into an assistant's words, with one language model as writer and checker. The one person with a long history is one person.
- Everything was built for English and German. Other languages have no tables yet.

## Data and licences

[WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) by the Allen Institute for AI is published under ODC-BY, the [Ubuntu chat logs](https://irclogs.ubuntu.com) are public. For the pen: public replies from [Bluesky](https://bsky.social), 2025 and 2026, without the people who had opted out of AI use or of being shown outside the network; only the `.words` files come from them, fingerprints of words that at least three people used. The files in [`crowd/`](../crowd) hold sums, weights and hashed pieces made from them, no text. The hashes save space and
are not meant as encryption; messages with long numbers, addresses, links or passwords were left out before hashing.
