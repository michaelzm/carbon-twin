<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
    <img src="docs/images/hero-light.svg" width="840" alt="Carbon Twin: your agent, in your words. 'Can I freeze cooked rice?' is answered without Carbon Twin, then by the twins of Kim, Tom, Eleanor and Sam, each in their own style.">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1f6fcb" alt="MIT license"></a>
  <a href="https://github.com/NousResearch/hermes-agent"><img src="https://img.shields.io/badge/Hermes_Agent-1.1.1_or_newer-1f6fcb" alt="for Hermes Agent 1.1.1 or newer"></a>
  <img src="https://img.shields.io/badge/learns-with_every_message-1f6fcb" alt="learns with every message">
  <img src="https://img.shields.io/badge/dependencies-none-1f6fcb" alt="no dependencies">
  <img src="https://img.shields.io/badge/runs-on_your_machine-1f6fcb" alt="runs on your machine">
</p>

# Carbon Twin: your AI agent, texting like you

Every assistant sounds like the same polite stranger. **Carbon Twin is a plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent) that makes yours text like you**: your words, your typos-on-purpose, your three short messages in a row instead of one neat paragraph.

It does not describe your style to a model and hope for the best. **It looks up how you said it last time.** Your own messages become a matrix of ones and zeros, and for every reply it finds the ones that come closest and lets the model say it that way. No training run, no second model, no cloud.

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

[See it](#one-question-the-same-facts-four-people) · [How it works](#how-it-works) · [Does it work?](#does-it-work) · [What sank](#the-lake-of-sunken-ships) · [Install](#install) · [Privacy](#privacy) · [The research](docs/research.md)

## One question, the same facts, four people

Kim, Tom, Eleanor and Sam each sent an assistant 56 short messages. Then their twins were asked whether the backup worked.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/voices-dark.svg">
  <img src="docs/images/voices-light.svg" width="840" alt="What the twin learned about each of the four people, their words and their look, and how it answers the question about the backup.">
</picture>

The four are made up, the answers are real and unedited: one run of [`docs/demo.py`](docs/demo.py) with a local model, Muse Glimmer 1.5 on one RTX 3090. It works the same way in German. In other languages it copies your look, without the pen:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/world-dark.svg">
  <img src="docs/images/world-light.svg" width="840" alt="Lucía's twin answers in Argentine Spanish, Jo's twin in casual German, in two short messages.">
</picture>

<details>
<summary>All answers of this run</summary>

**Do I need an umbrella today?** (forecast for today: dry until 2 pm, then rain (90 %), 14 °C, wind 35 km/h)

| | |
|---|---|
| *without* | Yes, if you're out after 2 pm — dry until then, then 90% chance of rain. With 35 km/h wind, a sturdy umbrella or rain jacket is advisable. |
| Kim | yesss if ur out after 2pm lol<br>its dry til then then rain 90% likely, 14°C and 35 km/h wind — so bring one tho the wind may turn it inside out<br>what if ur back inside by 2? then u dont need it lol |
| Tom | Yeah if you're out after 2pm mate<br>dry til then, then 90% chance of rain at 14°, wind 35km/h |
| Eleanor | Yes, if you're out after 2 pm.<br>It's dry until then, then rain is 90% likely, at 14°C with 35 km/h wind, so a waterproof coat may be better than an umbrella.<br>Hope that helps. |
| Sam | yes if youre out after 2pm its dry till then<br>then rain 90% likely<br>35 km/h wind may make an umbrella awkward |

**Did my backup work?** (backup: last run 03:12, ok, 48.2 GB; photos folder skipped (disk not mounted); next run tonight at 03:00)

| | |
|---|---|
| *without* | Partially. The 03:12 run completed OK (48.2 GB), but the photos folder was skipped because the disk wasn't mounted. Next run: tonight at 03:00. |
| Kim | partly lol<br>the 03:12 backup worked with 48.2 gb<br>but photos folder got skipped cuz the disk wasnt mounted<br>next run is tonight at 03:00 |
| Tom | Not completely mate<br>03:12 run finished ok with 48.2 GB backed up<br>but photos folder was skipped, disk wasn't mounted<br>next run's tonight at 03:00 |
| Eleanor | Mostly yes. Last run at 03:12 completed ok, 48.2 GB, but the photos folder was skipped because the disk was not mounted. Next run is tonight at 03:00. |
| Sam | not fully<br>run at 03:12 finished ok<br>backed up 48.2 gb<br>photos folder skipped, disk wasnt mounted<br>next run tonight at 03:00 |

**When does my train leave?** (train 723, platform 7, planned 16:48, 12 minutes late)

| | |
|---|---|
| *without* | 17:00 from platform 7 (train 723, 12 minutes late). |
| Kim | ngl train 723 is 17:00 platform 7<br>12 mins late from planned 16:48 lol<br>what if it gets delayed more tho |
| Tom | Train 723 from platform 7<br>due at 17:00, 12 mins late from its planned 16:48 departure |
| Eleanor | Train 723 leaves at 17:00 from platform 7.<br>It is 12 minutes late on the planned 16:48 departure. |
| Sam | its train 723 at 17:00 platform 7<br>planned 16:48, running 12 minutes late |

**Can I freeze cooked rice?** (cooked rice: cool it within an hour, freeze it for up to 3 months, reheat it until it is steaming hot)

| | |
|---|---|
| *without* | Yes. Cool it within an hour, freeze it for up to 3 months, and reheat it until steaming hot. |
| Kim | yesss, u can freeze cooked rice<br>cool it within an hour tho, freeze it for up to 3 months<br>reheat it until its steaming hot<br>what if u portion it first so u only thaw what u need lol |
| Tom | Yeah you can freeze cooked rice mate<br>Cool it within an hour<br>Freeze it up to 3 months<br>Reheat it till steaming hot |
| Eleanor | Yes. Cool cooked rice within an hour, freeze it for up to 3 months, and reheat it until it is steaming hot. |
| Sam | yes, freeze cooked rice works<br>cool within an hour<br>up to 3 months in freezer<br>reheat till steaming hot |

**¿Necesito paraguas hoy?** (pronóstico para hoy: seco hasta las 14, después lluvia (90 %), 14 °C, viento de 35 km/h)

| | |
|---|---|
| *without* | Sí, para después de las 14:00. Hasta entonces estará seco; después hay un 90 % de lluvia, con 14 °C y viento de 35 km/h. |
| Lucía | sí, recién después de las 14. está seco hasta las 14. después hay 90 % de lluvia. hace 14 °C con viento de 35 km/h |

**¿Anduvo la copia de seguridad?** (copia de seguridad: última a las 03:12, ok, 48,2 GB; carpeta Fotos omitida (disco no montado); próxima esta noche a las 03:00)

| | |
|---|---|
| *without* | Sí, anduvo a las 03:12, ok, con 48,2 GB. Se omitió la carpeta Fotos (disco no montado). La próxima es esta noche a las 03:00. |
| Lucía | sí, anduvo a las 03:12, ok, 48,2 GB. omitió la carpeta Fotos. el disco no estaba montado. la próxima es esta noche a las 03:00 |

**Brauch ich heute einen Regenschirm?** (Vorhersage für heute: trocken bis 14 Uhr, danach Regen (90 %), 14 °C, Wind 35 km/h)

| | |
|---|---|
| *without* | Ja, wenn du nach 14 Uhr unterwegs bist. Bis 14 Uhr bleibt es trocken, danach ist mit 90 % Regen zu rechnen (14 °C, Wind 35 km/h). |
| Jo | jo ab 14 uhr is regen mit 90% vorhergesagt, vorher bleibt's trocken<br>bei 35 km/h wind wird ein regenschirm schwer zu halten sein |

**Hat das Backup geklappt?** (Backup: letzter Lauf 03:12, ok, 48,2 GB; Ordner Fotos übersprungen (Platte nicht eingehängt); nächster Lauf heute Nacht um 03:00)

| | |
|---|---|
| *without* | Ja, letzter Lauf um 03:12 erfolgreich (48,2 GB). Der Ordner „Fotos“ wurde übersprungen, da die Platte nicht eingehängt war. Nächster Lauf heute Nacht um 03:00. |
| Jo | teilweise. letzter lauf 03:12 mit 48,2 gb ok, aber fotos wurde übersprungen, weil platte nicht eingehängt war. nächster lauf heute nacht 03:00 |

</details>

## How it works

Two questions, answered by two different parts. **What** would you say? And **how** would you type it?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/matrix-dark.svg">
  <img src="docs/images/matrix-light.svg" width="840" alt="The matrix: one row for every message of yours, one column for every word, a 1 where the word is in the message. The rows that share the rarest words with the reply show how you said it last time.">
</picture>

1. **Your agent works out the answer**, as always. Before that it reads how you weigh things up, and two or three moments of yours that fit.
2. **The matrix finds your examples.** Every message of yours was once put into the words of an assistant. So each row knows both: how an assistant would say it, and what you really typed. The reply is compared with all rows at once, rare words count more, and the twelve best rows become examples. Six fixed ones show the whole range.
3. **The model writes three to six drafts** from these examples, in one go.
4. **The drafts vote.** The one the others agree with most wins, a trick from machine translation. The odd one out is wrong more than twice as often as the winner.
5. **Two checks.** Code compares numbers, times and links. The model, asked anew, answers one question: does it still say the same? If not, the next draft gets its turn. If none passes, you get the plain answer.
6. **It is sent the way you type:** as several messages, if that is what you do. Hermes only stores the last of them, so before the agent reads its history the twin puts its replies together again, and it tells the agent that they are reworded. Without that the agent sees nothing but one-liners from itself and [starts to answer in one line](docs/research.md#seventh-lesson-the-agent-copies-itself).

**Only the chat is said again.** A mail draft, a message for somebody else, a list, a table or code stays letter for letter the way the agent wrote it. Your landlord does not get your slang.

A new message is one more row, a new word one more column. Nothing has to be trained again, and the ten thousandth message costs as much as the tenth.

> The matrix was [michaelzm](https://github.com/michaelzm)'s idea, typed into the terminal after a day in which cleverer things had failed. It beat all of them.

### It also learns how you think

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/minds-dark.svg">
  <img src="docs/images/minds-light.svg" width="840" alt="What sets the four people apart, compared with 4,340 others.">
</picture>

Nobody wrote these portraits. Carbon Twin counts what people do in a message (joke, contradict, ask why, compare, play with what-ifs; 31 such moves in English, 35 in German) and compares you with others, the way a psychological test is scored. What is far from the norm shapes the answer: somebody who always asks why gets the reason along with it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/loop-dark.svg">
  <img src="docs/images/loop-light.svg" width="840" alt="1 You write. 2 It guesses whether that was you or a stranger, before it learns. 3 It learns one small step. 4 The next answer uses it. And again with every message.">
</picture>

| | What it knows | How |
|---|---|---|
| **Pen** | how you would type *this* | the matrix, drafts that vote, two checks |
| **Voice** | what sounds like you and like nobody else | one step of logistic regression per message in a table of 131,072 weights, and a count next to it |
| **Moves** | what you do in a message: order, joke, contradict, ask why | look-up tables that a model taught once, compared with 4,340 people in English and 625 in German |
| **Moments** | every situation you were in, and what you said | an index like the one at the back of a book |
| **Habits** | your phrases, your half-finished sentences, your subjects | counted against the crowd |

**People change.** What you stop doing fades.

### Ask your twin

`/twin ask` answers as you would, and shows the messages of yours it is built on:

| *Should I buy a used e-bike?* | the twin says | based on, among others |
|---|---|---|
| Kim | ok but what if we get a used one and just fix it up lol, way cheaper ngl. how much tho and does the battery actually last? | five?? ngl thats kinda wild |
| Tom | Yeah nah, reckon give it a miss mate. Heaps of kays on it I reckon, and the battery'll be rooted. No dramas if you want one, just get a new one. | Heaps of kays on it I reckon |
| Eleanor | I dare say it will do perfectly well, if it only has to get you about. Do have the brakes and battery looked at first, though — one regrets the breakdowns one misses. Thank you for asking. | I dare say the cheaper one will do; it only has to boil water. |
| Sam | Probably not. Used means someone else's battery, brakes, and problems. If you do, check the battery health first, then ride it hard. Otherwise buy new and don't pretend it's a bargain. | suspicious. run them again |

`/twin ideas` goes one step further: things you have *never* said, but could have. It crosses your subjects with your habits of thinking and looks for pairs that have never met:

| | could have said |
|---|---|
| Kim | ok but what if we sort the study days by how likely i am to actually show up lol<br>ngl can we keep saturday completely empty, like zero notifications too |
| Tom | Grab the ute keys, we're fixing that fence post before it goes again<br>Skip the reviews, just tell me how much it weighs and if it fits in the tray |
| Eleanor | Oh dear, not again — the lights have gone out in the hall, and I dare say it is the wiring once more.<br>Oh dear, I have quite run out of sugar. Might honey do instead for the tea cakes? |
| Sam | show me the numbers again, I don't believe that spike<br>two lines max, what changed |

And once a day it writes down what you might bring up next and seals it. Most of these guesses will miss, because nobody can know your next message. When one comes true, `/twin` shows it to you.

## Does it work?

**The exam.** 30 German and 30 English strangers were set aside on the first day. Their twins knew 64 messages each and had to say 465 replies. It was run once, after the code was finished.

| German / English | in an assistant's words | **said by the twin** | the person's own message |
|---|---|---|---|
| **Does it sound like you?** Eight messages, ten people: how often is the right one found? | 47% / 66% | **83% / 88%** | 90% / 90% |
| **Does it look human?** Next to the real message: how often does a detector find out which is which? | 78% / 78% | **60% / 59%** | 50% = it cannot tell |
| **Does it still say the same?** Asked anew, the model says yes | | **over 99% / over 99%** | |
| **Does it make sense?** | | **over 99% / 99%** | 95% / 97% |

It is not perfect. The detector is right in six of ten cases, where five would be pure guessing. Closing that gap comes next.

**It gets better with every message.** The line-up: ten messages, one really by the person, nine by other people in a very similar moment. How often does the part that knows your voice and your moments find the right one?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/curve-dark.svg">
  <img src="docs/images/curve-light.svg" width="840" alt="Learning curves of three groups of strangers, from 10 to 3,000 messages. Writing to an assistant, English: from 50 to 76 percent after 300 messages. In a chat room, English: from 35 to 74 percent. In a chat room, German: from 27 to 70 percent. Guessing would be 10 percent.">
</picture>

The pen gains from a long history too. One person let me use several thousand of their own chat messages: looking up the examples instead of always showing the same ones, and letting the drafts vote, brought it from 27 to 39 on the question "does it change the same words the person changed?".

You don't have to believe any of this. `/twin` shows a test for *you*, on every message you send, and how it has improved since the beginning.

## The lake of sunken ships

This version took one long day and night and 94 measured experiments. 40 of them sank, including some of my favourites. An experiment counts as sunk when it did not beat something simpler on messages that had been kept back.

| The idea | What it was up against | What happened |
|---|---|---|
| **A small language model of its own**, trained on public chats to write like a human, on the processor | the big model with examples | Broke every third German message (62% made sense, real ones 91%), and only 9 of 100 still said the same thing (real ones 45, on a very strict count). A dozen versions, a day of work, gone |
| **Dijkstra**: all drafts become one net of words, the best path through it is the message | choosing one draft | Worse on every measure. A message is one breath, glued parts get noticed and facts fall out at the seams |
| **PageRank**: relatives of the matching messages, and their relatives, with damping | the matches alone | 22.0% against 22.0%. The best damping was close to zero, so the depth did nothing |
| **Reference twins**: borrow from strangers who write like you | random strangers | No better than random strangers, and both worse than nothing |
| **Rules against AI language** (humanizer prompts) | the same model without them | Easier to spot as AI, and twice as long |
| **The strongest prompt I could write**: counted style sheet, 40 messages, 12 examples | 12 examples | A caricature. Recognised more easily than the person, not one bit more human |
| **A second session that criticises the draft** | the first draft | An even better caricature, for twice the time |
| **Always the draft that is most typical of you** | any draft | Half as long as real messages, and always the same three words |
| **Swapping single words** for yours | not swapping | Room for 0.3 words per message, not worth the risk |
| **A phrase table**: their words → your words | your commonest words | Seven of eight suggestions wrong |
| **The matrix as a word list** in the prompt | the same prompt without it | No gain, rather a little worse |
| **The matrix as the judge** of the drafts | any draft that passes the checks | Clearly worse. It is a finder, not a judge |
| **XGBoost and logistic regression** to learn the weights of the matrix | two lines of code: rare words count more | A tie |
| **Embeddings** to find similar messages | shared words | A tie, and they would need a second model |

What stayed afloat is almost embarrassingly plain: a matrix, a vote, two checks. All numbers, the tests and the mistakes in them are in [the research behind it](docs/research.md).

## Install

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

Chat as usual. You need Hermes 1.1.1 or newer and a model that can answer in JSON. The pen starts after about 15 messages in English or German. Until then, and in other languages, your twin copies your look: capitals, full stops, emojis, spellings.

**Want a head start?** There are two:

- **Your WhatsApp chats.** Export a chat (*More → Export chat → Without media*), put the file into the folder that `/twin import whatsapp` names, and send `/twin import whatsapp Your Name`. Only the messages under your own name are read, everything else in the file is skipped. Messages with links, addresses, long numbers or passwords never become examples.
- **Your older chats with your agent.** `/twin import` reads them in the order you wrote them. It asks first, because Hermes' archive does not say who wrote a message: only do this if nobody else writes with your agent there.

The pairs for the matrix are made in quiet moments, eight messages per model call.

Settings in `~/.hermes/config.yaml`, all optional:

```yaml
plugins:
  entries:
    carbon-twin:
      settings:
        platforms: []            # empty: every messenger; or a list like [signal, cli]
        language: auto           # auto, en or de: language of /twin
        separate_messages: true  # false: one message with line breaks instead of several
        quiet_minutes: 3         # how long the chat has to be quiet before it uses the model
        read_archive: false      # true: learn from your older chats without asking
auxiliary:
  carbon_twin:                   # the model that writes the drafts, if it should not be your main one
    reasoning_effort: none       # it answers at once instead of thinking first: somebody is waiting
```

**Coming from 0.3?** Update and restart, your messages move along.

Later: `hermes plugins update carbon-twin`, or `hermes plugins remove carbon-twin` if you want your polite stranger back.

## Ask it what it knows: /twin

This is what Kim sees:

```text
Carbon Twin: on
Counted: 56 messages.
Pen: 48 of your messages to write from.
Ear: among ten messages, nine of them from strangers, I find yours in 94 % of cases, before I have learned from it (at the beginning 95 %, by chance 10 %).
Likeness: 88 % (0 % = a typical user, 100 % = your own messages; test rounds: 1).
Foresight: 5 predictions about what you will bring up are sealed.

How you think, compared with 4340 other people:
1. jokes: 7.4×
2. plays with what-ifs: 4.9×
3. agrees quickly: 1.5×
Rarely: asks for plain facts (0.4×)

Look: usually 5 to 8 words per message, about 7 per sentence; starts with a small letter; writes a small i; no full stop at the very end (between sentences yes); dont, thats, im without apostrophe; hardly any commas; emojis like 🔥 (now and then); never an exclamation mark; writes tho (though), ok (okay), lets (let's), kinda (kind of); writes in one go, no lists and no line breaks
Words: ngl, lol, actually
Short reactions: lets gooo 🔥

/twin ask … · ideas · why · off · light · full · think on · forget 2 · learn · import · card · delete
```

| Command | What it does |
|---|---|
| `/twin` | everything it knows, and how well |
| `/twin ask would I ...?` | answers as you, with the messages it is based on |
| `/twin ideas` · `ideas garden` | three things you have never said but could have, about anything or about one subject |
| `/twin why` | which messages of yours the last reply looked at |
| `/twin off` · `light` · `full` | off (keeps learning) · only words and manner, normal spelling · everything |
| `/twin think on` · `think off` | the pen thinks a little before it writes, replies take longer · answers at once (the default) |
| `/twin forget 2` · `forget kinda` | drops way 2, or that word, and never uses it again |
| `/twin learn` · `import` · `import whatsapp` | learn at the next quiet moment · from your older chats · from an exported chat |
| `/twin card` | the card exactly as the model gets it |
| `/twin delete yes` | deletes everything about you |

German works too: `frag`, `ideen`, `warum`, `aus`, `leicht`, `voll`, `vergiss 2`, `lernen`, `einlesen`, `karte`, `löschen ja`.

## Privacy

What it knows about you is personal, so it is built to stay with you:

- **One file, on your machine.** A SQLite file in `<HERMES_HOME>/plugin-data/`, readable only by the user Hermes runs as: up to 20,000 of your messages, how an assistant would have put the newest 3,000 of them, the tables, the predictions. The sender is stored as a hash.
- **No telemetry, no other service.** The only thing it talks to is the model you already chat with. If that model runs in a cloud, your card and some of your messages go there too. With a local model, nothing leaves your machine.
- **Only your own messages** in direct chats, and older ones only after you say yes. Left out: quotes, commands, pasted or very long text, code, links, picture descriptions, group chats, scheduled jobs, sub-agents. Of voice notes only the words count, because their commas come from the speech recogniser.
- **Everybody has their own twin.** Someone else writing to your agent neither sees yours nor changes it.
- Messages with passwords, codes, long numbers or links never become examples.
- **Please do not import somebody else.** A twin of another person needs that person's yes.

## Questions

**Is this an AI clone of me?**
It is the part of you that shows in your messages: how you write, what you look at, how you weigh things up. What you know and what you decide stays with you. `/twin ask` is a well-founded guess, and it shows you on what it is founded.

**How long until it sounds like me?**
The look needs about 20 messages, the pen about 15 pairs. From there on every message helps, because the matrix has one more row to choose from. In my tests the examples got better all the way up to 8,000 messages.

**Does it make my agent worse at answering?**
It says the answer again, so something can get lost. That is what the two checks are for: in the exam a fresh look found the meaning unchanged in more than 99 of 100 replies, and of drafts that were wrong on purpose 2 to 3 in 100 slipped through. If no draft passes, you get your agent's own words. What the agent reads about you before it answers does no harm either: with it 97% of the answers to 96 everyday messages were fine, without it 92% (five made-up people, marked by a model). Lists, tables, code and mails are never touched, only the sentences before and after them.

**Will it copy my typos?**
It copies what you do all the time or on purpose, like `tho` or `u`. A slip that happened once can turn up when that message happens to be the best example.

**Will it write to other people as me?**
No. It is for the chat between you and your agent. Mails, letters and messages for others are never said again, they stay exactly as the agent wrote them.

**Which languages?**
English and German have everything. Spanish, French, Italian, Portuguese, Dutch, Polish, Turkish, Swedish, Indonesian, Russian and Ukrainian are recognised and get your look and your moments, but not the pen, voice, moves and habits: these need tests and tables of how other people write. [`tools/`](tools) builds the tables from any collection of chats, and I am happy about pull requests.

**Which models and messengers work?**
Tested with Muse Glimmer 1.5 on a 24 GB graphics card and with Signal. Any model Hermes can use should do if it answers in JSON, and any messenger with direct chats. For the terminal, add `cli` to `platforms`.

**What does it cost?**
Time, mostly. With Muse on one RTX 3090 the pen adds about two seconds to a short reply, two to four seconds up to 60 words, and up to eight for a long one. The matrix needs 1.5 thousandths of a second of that. On top come one call for every eight new messages of yours and about five a day, all in quiet moments. With a local model that costs electricity; with a paid one, count on two to four thousand tokens read and one to three hundred written per reply.

**What are its limits?**
It learns from what you type, so it knows how you text, not how you talk. And it is only as funny as you are.

## Under the hood

Plain Python, no packages.

| File | What it does |
|---|---|
| `engine.py` | when to do what, `/twin` |
| `pen.py`, `guard.py` | says the reply your way: the matrix, the drafts, the vote · what must not change |
| `voice.py` | what sounds like you: the counter and the online learner |
| `moves.py` | what you do in a message, compared with the norm |
| `moments.py` | the index of your past situations |
| `habits.py`, `wording.py` | your phrases, sentence frames and subjects, and the pairs that have never met |
| `look.py` | capitals, end marks, emojis, spellings: for voice replies, `light` and languages without the pen |
| `card.py` | what the model reads before it answers |
| `learn.py` | what needs the model in quiet moments: sorting, testing, predictions, `/twin ask` |
| `chats.py`, `archive.py` | the head start: an exported WhatsApp chat, your older chats |
| `mind.py`, `store.py`, `own.py` | one person, their file, which part of a message is really theirs |
| `crowd/` | how everybody else writes and what they do: sums, weights and hashes, no texts |
| `tools/` | builds the files in `crowd/`, for your language too |
| `tests/` | `python3 tests/test_twin.py`, no model and no Hermes needed, made-up people only |
| `docs/` | [the research](docs/research.md), the demo and the pictures |

Try the demo with your model:

```bash
python3 docs/demo.py --url http://127.0.0.1:8000/v1 --model my-model && python3 docs/images.py
```

## Thanks to

- [WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) (Allen Institute for AI, ODC-BY) and the public [Ubuntu chat logs](https://irclogs.ubuntu.com): the crowd, the norm and strangers for the tests come from there. This repository contains sums, weights and hashes made from them, none of their texts. The pen was tested with public replies from [Bluesky](https://bsky.social) from 2025 and 2026, without the people who don't want to be used for AI. From them comes only the list of ordinary words for the fact check: fingerprints of words that at least three people used.
- The papers this is built on: [LambdaG](https://arxiv.org/abs/2403.08462) for the counter, [text distortion](https://aclanthology.org/E17-1107/) for telling manner from subject, minimum Bayes risk decoding for the vote, the "traceback" studies of usage-based linguistics for sentence frames, and [the mega-study of digital twins](https://arxiv.org/abs/2509.19088) for showing what goes wrong. More in [the research behind it](docs/research.md).
- First names from [Wikidata](https://www.wikidata.org) (CC0), as hashes. The small-word lists for recognising languages were counted in sentences from [Tatoeba](https://tatoeba.org) (CC BY 2.0 FR).

## More for your Hermes

- [Carbon Atlas](https://github.com/michaelzm/carbon-atlas): the whole self-hosted setup this twin grew up in, from the local model to memory, web search, mail and smart home, each part tested and documented
- [Carbon Shelf](https://github.com/michaelzm/carbon-shelf): photograph your shelves and let your agent know every book you own

---

If your twin says something you would have said, leave a ⭐. It helps others find theirs. MIT license.
