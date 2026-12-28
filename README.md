<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
    <img src="docs/images/hero-light.svg" width="840" alt="Carbon Twin: your agent, in your words. 'Do I need an umbrella today?' is answered without Carbon Twin, then by the twins of Kim, Tom, Eleanor and Sam, each in their own style.">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1f6fcb" alt="MIT license"></a>
  <a href="https://github.com/NousResearch/hermes-agent"><img src="https://img.shields.io/badge/Hermes_Agent-1.1.1_or_newer-1f6fcb" alt="for Hermes Agent 1.1.1 or newer"></a>
  <img src="https://img.shields.io/badge/training-none-1f6fcb" alt="no training">
  <img src="https://img.shields.io/badge/dependencies-none-1f6fcb" alt="no dependencies">
  <a href="#also-in-your-language"><img src="https://img.shields.io/badge/languages-13-1f6fcb" alt="13 languages"></a>
</p>

# Carbon Twin: a digital twin of how you write

Assistants all sound like the same polite stranger. **Carbon Twin is a plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent) that learns how you write and lets your agent write back the same way**: your words, your slang, your small letters, your rhythm, your way of reacting.

It learns from every chat, tests itself, and forgets what you no longer do. There is nothing to train and no second model to run. It uses the model your agent already has, and everything it learns stays in one file on your machine.

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

[How it learns](#how-it-learns) · [Does it work?](#does-it-work) · [Install](#install) · [Privacy](#privacy) · [Questions](#questions)

## One question, the same facts, four people

Kim, Tom, Eleanor and Sam each sent an assistant 56 short messages. Then their twins were asked whether the backup worked.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/voices-dark.svg">
  <img src="docs/images/voices-light.svg" width="840" alt="What the twin learned about each of the four people, their words and their look, and how it answers the question about the backup.">
</picture>

The four are made up, the answers are real: one run of [`docs/demo.py`](docs/demo.py) with a local model, Muse Glimmer 1.5 on one RTX 3090. They are unedited, and all of them are here:

<details>
<summary>All answers of this run</summary>

**Do I need an umbrella today?** (forecast for today: dry until 2 pm, then rain (90 %), 14 °C, wind 35 km/h)

| | |
|---|---|
| *without* | Yes, if you'll be out after 2 pm — 90% chance of rain, 14 °C, and windy (35 km/h). |
| Kim | yeah after 2 pm lol. dry before that but 90% rain after, 14 °C and wind 35 km/h ngl. umbrella kinda useless in that wind tho 🔥 |
| Tom | Yeah, take one if you're out after 2 pm mate. Dry until then, then 90% rain at 14 °C with 35 km/h wind |
| Eleanor | Yes, rather, if out after 2 pm; dry until then, then 90 % rain at 14 °C, wind 35 km/h. |
| Sam | yes if youre out after 2pm. dry until then, then 90% rain. 14 degrees and 35 km/h wind, so take a sturdy one |

**Did my backup work?** (backup: last run 03:12, ok, 48.2 GB; photos folder skipped (disk not mounted); next run tonight at 03:00)

| | |
|---|---|
| *without* | Mostly — last run at 03:12 completed OK (48.2 GB), but your photos folder was skipped because the disk wasn't mounted. Next run is tonight at 03:00. |
| Kim | kinda worked ngl. last run 03:12 was ok and 48.2 gb backed up. photos folder skipped tho cos the disk wasnt mounted. next run tonight at 03:00 |
| Tom | Yeah mostly mate, last run 03:12 was ok at 48.2 GB, photos folder skipped though as disk wasn't mounted, next run tonight at 03:00 |
| Eleanor | Mostly, yes. Last run at 03:12 was ok, 48.2 GB, but the photos folder was skipped as its disk was not mounted; next run is tonight at 03:00, do mount it first. |
| Sam | mostly yes, last run 03:12 was ok, 48.2 gb backed up, but photos folder was skipped, disk wasnt mounted, next run is tonight at 03:00 |

**When does my train leave?** (train 723, platform 7, planned 16:48, 12 minutes late)

| | |
|---|---|
| *without* | Train 723 from platform 7 leaves at 17:00 — 12 minutes late (planned 16:48). |
| Kim | nooo train 723 is 12 minutes late tho. planned 16:48 so 17:00 now, platform 7 lol |
| Tom | Yeah, train 723 from platform 7 leaves at 17:00 mate, twelve minutes late |
| Eleanor | Train 723, platform 7, planned 16:48, is 12 minutes late, so 17:00. |
| Sam | train 723 from platform 7. planned 16:48, 12 minutes late, so 17:00 |

**Can I freeze cooked rice?** (cooked rice: cool it within an hour, freeze it for up to 3 months, reheat it until it is steaming hot)

| | |
|---|---|
| *without* | Yes. Cool it within an hour, freeze it for up to 3 months, and reheat it until it is steaming hot. |
| Kim | yesss you can freeze cooked rice. cool it within an hour first tho. it lasts up to 3 months in the freezer. just reheat it until its steaming hot lol |
| Tom | Yeah you can freeze cooked rice mate. Cool it within an hour first. It keeps for up to 3 months frozen. Reheat it until it is steaming hot |
| Eleanor | Splendid; do cool it within an hour, freeze it for up to three months, and reheat it until steaming hot. |
| Sam | yes, you can freeze cooked rice. cool it within an hour first, then freeze it for up to 3 months. reheat it until its steaming hot |

**¿Necesito paraguas hoy?** (pronóstico para hoy: seco hasta las 14, después lluvia (90 %), 14 °C, viento de 35 km/h)

| | |
|---|---|
| *without* | Sí, si sales después de las 14: hay un 90 % de probabilidad de lluvia. Hasta las 14 estará seco. Con viento de 35 km/h, mejor lleva también una chaqueta impermeable. |
| Lucía | sí, llevá uno che. seco hasta las 14 y después lluvia 90 %, 14 °C y viento de 35 km/h |

**¿Anduvo la copia de seguridad?** (copia de seguridad: última a las 03:12, ok, 48,2 GB; carpeta Fotos omitida (disco no montado); próxima esta noche a las 03:00)

| | |
|---|---|
| *without* | Sí. Última a las 03:12, ok, 48,2 GB. Carpeta Fotos omitida (disco no montado). Próxima esta noche a las 03:00. |
| Lucía | dale, anduvo posta. fue a las 03:12 y quedó ok, 48,2 gb. la carpeta fotos quedó omitida, el disco no estaba montado. la próxima es esta noche a las 03:00 |

**Brauch ich heute einen Regenschirm?** (Vorhersage für heute: trocken bis 14 Uhr, danach Regen (90 %), 14 °C, Wind 35 km/h)

| | |
|---|---|
| *without* | Ja, ab 14 Uhr – dann ist Regen mit 90 % Wahrscheinlichkeit vorhergesagt. Bei 35 km/h Wind ist ein Schirm aber eher schlecht nutzbar, nimm lieber eine Regenjacke. |
| Jo | jo nimm halt einen mit, bis 14 uhr ist es trocken. danach regen mit 90 %, 14 °c und wind 35 km/h |

**Hat das Backup geklappt?** (Backup: letzter Lauf 03:12, ok, 48,2 GB; Ordner Fotos übersprungen (Platte nicht eingehängt); nächster Lauf heute Nacht um 03:00)

| | |
|---|---|
| *without* | Ja, der letzte Lauf um 03:12 war erfolgreich (48,2 GB). Ausnahme: Der Ordner Fotos wurde übersprungen, da die Platte nicht eingehängt war. Nächster Lauf: heute Nacht um 03:00 |
| Jo | jo, der letzte lauf um 03:12 war ok, 48,2 gb sind drauf. fotos halt übersprungen, weil die platte nicht eingehängt war. nächster lauf ist heute nacht um 03:00 |

</details>

## Also in your language

Lucía writes Argentine Spanish, Jo writes German:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/world-dark.svg">
  <img src="docs/images/world-light.svg" width="840" alt="Lucía's twin answers in Argentine Spanish, Jo's twin in casual German.">
</picture>

Carbon Twin recognises 13 languages: English, German, Spanish, French, Italian, Portuguese, Dutch, Polish, Turkish, Swedish, Indonesian, Russian and Ukrainian. If you mix two of them, it learns a style for each.

English and German are tested on real people and Spanish on Lucía. For the other ten, only the recognition is tested so far. If your twin sounds off in your language, [open an issue](https://github.com/michaelzm/carbon-twin/issues), that is the fastest way to make it better. Chinese, Japanese and Thai do not work yet, because they put no spaces between words.

## How it learns

Ask a model to describe how somebody writes and you get a horoscope: flattering, half wrong, and nobody ever checks it. Carbon Twin treats everything it believes about you as a **bet on your next messages**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/loop-dark.svg">
  <img src="docs/images/loop-light.svg" width="840" alt="1 You write 'five?? ngl thats kinda wild'. 2 An average person would write the same in ordinary words. 3 The difference is a bet: ngl, kinda, thats, small letters. 4 Your next messages decide whether it stays or is forgotten.">
</picture>

To know what is typical of *you*, it needs something to compare with. So your own model also writes each of your messages the way an average person would have put it. It learns in three layers:

| Layer | Example | How it is learned | How it gets into a reply |
|---|---|---|---|
| **Look** | small letters, no full stop, `u` for `you`, 🔥 | counted by code | by code, after the reply is written, as often as you do it |
| **Words** | `ngl`, `you feel me` (at the end), `noted` as a whole reply, never `please` | you compared with the average person: single words and phrases of up to five | the model sees each one the way you use it, dice decide how often |
| **Ways** | "tests an explanation with a counterexample" | noticed by the model, proven by bets | the model gets it as a short instruction |

### It forgets, too

People change. A habit you drop loses points every day and is gone after one to three weeks, depending on how well proven it was:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/life-dark.svg">
  <img src="docs/images/life-light.svg" width="840" alt="The points of a habit over time: in use from day 3, dropped by the person on day 10, forgotten on day 24. A wrong guess is thrown out after three days.">
</picture>

<details>
<summary>One round of learning, step by step</summary>

It runs once a day, a few quiet minutes after a chat, and in the first days after every chat. It takes about 8 short model calls, 15 to 20 seconds on one RTX 3090.

1. **Average.** What would an average person have written instead? And what would they have sent in the same situation?
2. **Test.** The twin rewrites the average versions with what it knew *before*. A small classifier that knows your older messages says how much that sounds like you: 0% is the average person, 100% is you, more is a parody. The result turns the volume: overdone means fewer of your words next time, too tame means more. New favourite words are sorted once: a manner of speaking (`you feel me`) may appear in answers, a way of asking (`can u`) may not, because it would change what the answer says.
3. **Bets.** Your real messages and the average ones are shuffled. The model marks where each trait shows, without knowing which is which.
4. **Points.** Won bets add up to 1 point, lost ones cost up to 1, a round without any sign costs 0.4, and every round costs 3%. From 2 points on two different days a trait is used, below 1 it is forgotten.
5. **New traits.** What did you do that the average person did not? At most three new ones, starting at 0 points. Whatever could make an answer wrong, vague or invented is thrown out at once: a trait may shape the manner of an answer, never its content.

Points are for the ways. Look and words fade by themselves, because old messages count less and less: half after 80 messages for the look, half after 120 for the words.

</details>

<details>
<summary>What happens before and after a reply</summary>

Before the reply, the model gets a short card about you: look, words, proven ways and five typical messages of yours. In between, one line is enough. It works out the answer first and then says it your way.

After the reply is written, code gives it your look: capitals, end marks, emojis, habitual spellings. Numbers, links, code, quotes and file names are never touched. If a check finds any other change, the reply goes out as it was.

</details>

## Does it work?

I tested it on twelve strangers who have nothing to do with this project: frequent writers from the open [WildChat](https://huggingface.co/datasets/allenai/WildChat-1M) data, 8 in English and 4 in German, 48 to 168 of their messages each.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/numbers-dark.svg">
  <img src="docs/images/numbers-light.svg" width="840" alt="99%: median likeness in 36 tests with strangers. 0 of 192: facts lost in the replies of twelve twins. 110 of 144: replies matched to the right person by style alone (chance: 72). 0.1 s: before the first reply of a chat, 5 to 18 ms later">
</picture>

The twin never grades itself on what it has learned from. Every round it is tested on new messages first:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/likeness-dark.svg">
  <img src="docs/images/likeness-light.svg" width="840" alt="36 tests with eleven strangers. The median likeness is 99 percent, 26 of the 36 tests lie between 80 and 120 percent. The first tests scatter widely, later ones less.">
</picture>

| Question | Result |
|---|---|
| **Does it hit the style?** The twin rewrites the average versions of new messages, a classifier compares: 0% is the average person, 100% the real one | Median 99% over 36 tests, 26 of them between 80 and 120%. In a person's first test it is 29 points off on average, in the last one 17 |
| **Do the facts survive?** Six questions with made-up facts: weather, backup, printer, heating, medicine, train | None of 192 facts lost across the twelve twins |
| **Can you tell whose twin it is?** One reply from a person's own twin, one from another person's | A classifier that counts look and words: 110 of 144 right, chance would be 72. A model as a blind judge: 43 of 72, chance would be 36 |

**What the numbers also say**

- After so few messages, look and words carry almost everything. Of 131 proposed **ways** only two had proven themselves by then. They need weeks, not days.
- One of the twelve writes so much like the average person that there was nothing to measure.
- Terse people were the hard case. In a test with the six made-up writers, their twins first dropped every fifth fact and wrote "rain is likely" instead of 90%. One more line in the instruction fixed that: from 21 of 96 lost facts to none. If your twin ever leaves something out, please [tell me](https://github.com/michaelzm/carbon-twin/issues).

## Install

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

That is all: chat as usual, and it learns in the quiet moments. You need Hermes 1.1.1 or newer and a model that can answer in JSON.

**Want a head start?** Send `/twin import`. It learns from your older chats with your agent, so your twin does not begin at zero. It asks first, because Hermes' archive does not say who wrote a message: only do this if nobody else writes with your agent there.

<details>
<summary>On Hermes 1.0.3 to 1.1.0</summary>

Install version 0.2.0. What it has learned moves along when you update later.

```bash
hermes plugins install michaelzm/carbon-twin --ref 1dec1ee84b5fe270ec1570b8c9054acd28bba748 --enable
```

</details>

Settings in `~/.hermes/config.yaml`, all optional:

```yaml
plugins:
  entries:
    carbon-twin:
      settings:
        platforms: []            # empty: every messenger; or a list like [signal, cli]
        language: auto           # auto, en or de: language of /twin and of the traits
        quiet_minutes: 3         # how long the chat has to be quiet before it learns
        read_archive: false      # true: learn from your older chats without asking
```

Later: `hermes plugins update carbon-twin`, or `hermes plugins remove carbon-twin` if you want your polite stranger back.

## Ask it what it knows: /twin

You can always look into its head. This is what Kim sees:

```text
Carbon Twin: on
Likeness: 95 % in the last test.
(0 % = an average person, 100 % = you, more = overdone)
Learned from 48 messages in 2 rounds; 5 new ones are waiting.

Look: usually 5 to 8 words per message, about 7 per sentence; starts with a small
  letter; writes a small i; no full stop at the very end (between sentences yes);
  dont, thats, im without apostrophe; hardly any commas; emojis like 🔥 (now and then);
  never an exclamation mark; writes tho (though), ok (okay), lets (let's), kinda (kind
  of); writes in one go, no lists and no line breaks
Words: lol, ngl, nooo, yesss, lets gooo
Short reactions: lets gooo 🔥
Left out: please

On trial: 1 · forgotten so far: 0

/twin off · light · full · forget 2 · learn · import · card · delete
```

| Command | What it does |
|---|---|
| `/twin` | what it knows: likeness, look, words, proven ways, what it forgot last |
| `/twin off` · `light` · `full` | off (keeps learning) · only words and manner, normal spelling · everything |
| `/twin forget 2` · `forget kinda` | drops way 2, or that word, and never learns it again |
| `/twin learn` | learn at the next quiet moment instead of once a day |
| `/twin import` | learn from your older chats, after you have confirmed it |
| `/twin card` | the card exactly as the model gets it |
| `/twin delete yes` | deletes everything about you |

German works too: `aus`, `leicht`, `voll`, `vergiss 2`, `lernen`, `einlesen`, `karte`, `löschen ja`.

## Privacy

What it knows about you is personal, so it is built to stay with you:

- **One file, on your machine.** A SQLite file in `<HERMES_HOME>/plugin-data/`, readable only by the user Hermes runs as: your last 800 messages, their average versions, traits and rounds. The sender is stored as a hash.
- **No telemetry, no other service.** The only thing it talks to is the model you already chat with. If that model runs in a cloud, your card goes there too. With a local model, nothing leaves your machine.
- **Only your own messages** in direct chats, and older ones only after you say yes. Voice notes count for words and ways, but not for the look, because their commas come from the speech recogniser. Left out: quotes, commands, pasted or very long text, code, links, picture descriptions, group chats, scheduled jobs, sub-agents.
- **Everybody has their own twin.** Someone else writing to your agent neither sees yours nor changes it.
- **Some things are never written down:** traits about health, religion, politics, origin or relationships. Messages with passwords, codes, long numbers or links never become examples.

## Compared with other ways

| | A style prompt | A fine-tuned clone | Carbon Twin |
|---|---|---|---|
| What you do | describe yourself and keep it up to date | collect your texts, train, host the result | install it and keep chatting |
| When you change | stays as it was | train again | learns and forgets by itself |
| Who checks it? | nobody | you, by reading | a test on new messages in every round |
| Your model | any | the one you trained | the one your agent uses, also after you switch |
| Best for | simple wishes like "short, no emojis" | going deep, if you have a lot of text | a twin that keeps up with you |

## Questions

**Is this an AI clone of me?**
It copies how you write. What you know and what you decide stays with you. Your agent keeps its own role and its own facts, it just stops sounding like a brochure.

**How long until it sounds like me?**
With `/twin import`, minutes. From zero it needs about 20 typed messages for the look, 40 for words, and some weeks for ways.

**Does it make my agent worse at answering?**
The answer is worked out first and then put into your words, and your look is applied by code that cannot change a number. In the test with twelve strangers not one of 192 facts got lost.

**Will it copy my typos?**
No. It copies spellings you use on purpose or all the time, like `tho` or `u`.

**Will it write to other people as me?**
No. It is for the chat between you and your agent. Mails, letters and files for others stay as direct as you are, but get the form that suits the occasion. It also cannot learn somebody else from their chats: it only knows people who write to your agent themselves.

**Which models and messengers work?**
Tested with Muse Glimmer 1.5 on a 24 GB graphics card and with Signal. Any model Hermes can use should do if it answers in JSON, and any messenger with direct chats. For the terminal, add `cli` to `platforms`. Reports are welcome.

**What does it cost?**
0.1 s before the first reply of a chat, 5 to 18 ms before later ones, and one round of learning a day: about 8 short model calls.

**What are its limits?**
It learns how you write *to an assistant*, because that is all it sees. How you write to friends may differ. And it is only as funny as you are.

## Under the hood

About 1,200 lines of plain Python, no packages.

| File | What it does |
|---|---|
| `engine.py` | when to do what, `/twin` |
| `look.py` | measures the look, finishing touch |
| `wording.py` | your words against the average person's |
| `learn.py` | the learning round: average, test, bets, points, new traits |
| `ear.py` | the classifier behind the likeness |
| `card.py` | the card the model reads, in English and German |
| `own.py` | which part of a message is really yours, and in which language |
| `store.py`, `archive.py` | the file, and the head start from older chats |
| `__init__.py`, `plugin.yaml` | the connection to Hermes through its plugin SDK: three hooks and one command |
| `tests/` | `python3 tests/test_twin.py`, no model and no Hermes needed, made-up people only |
| `docs/` | `demo.py` learns the people above with your own model, `images.py` draws the pictures from the results |

Try the demo with your model, it takes about a minute per person:

```bash
python3 docs/demo.py --url http://127.0.0.1:8000/v1 --model my-model && python3 docs/images.py
```

## Where the ideas come from

- Example messages work better than descriptions, and informal writing is the hardest to copy: [Catch Me If You Can? Not Yet](https://arxiv.org/abs/2509.14543)
- Learning a preference from the difference between two versions of a text: [PRELUDE / CIPHER](https://arxiv.org/abs/2404.15269)
- Only keep a trait that comes back, predicts and sets apart: [nuwa-skill](https://github.com/alchaincyf/nuwa-skill). What such projects lack, a measure of likeness and forgetting: [Distilling persons into agents](https://davidlxu.github.io/posts/2026/04/distilling-persons-into-agents)
- Digital twins by retraining the model: [WeClone](https://github.com/xming521/WeClone), [Second Me](https://arxiv.org/abs/2503.08102)
- Tested on writers from [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) (ODC-BY). None of their texts are in this repository. The small-word lists for recognising languages were counted in sentences from [Tatoeba](https://tatoeba.org) (CC BY 2.0 FR).

## More for your Hermes

- [Carbon Atlas](https://github.com/michaelzm/hermes-improvement-kit): the whole self-hosted setup this twin grew up in, from the local model to memory, web search, mail and smart home, each part tested and documented
- [Carbon Shelf](https://github.com/michaelzm/bookhawk): photograph your shelves and let your agent know every book you own

---

If your twin says something you would have said, leave a ⭐. It helps others find theirs. MIT license.
