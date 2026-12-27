# Carbon Twin: a digital twin of how you write

**A plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent) that learns your writing style from your chats and lets your agent reply like you.**
Your words, your slang, your phrases, your rhythm, your way of reacting. It learns from every chat, tests itself, and forgets what you no longer do.
No fine-tuning, no second model, no extra service: it runs on the model Hermes already uses, and what it learns is stored only on your machine.

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

> You: `can u check if the backup ran`
> Agent before: *Your backup completed successfully at 03:12. It is 48.2 GB in size. However, the photos folder was skipped because the disk was not mounted.*
> Agent after two weeks: *yea ran at 03:12, 48.2 GB. but it skipped the photos folder, disk wasnt mounted*

(Made-up example. No text in this repository comes from a real person's chat.)

## The idea: every trait is a bet on your next messages

Asking a model "describe this person's style" gives a nice text that is half wrong and never gets corrected. Carbon Twin does it the other way round:
whatever it believes about you has to **predict your next messages**. A trait that keeps showing up wins points. One that everybody has, or that you
stopped showing, loses points and is forgotten.

To know what is typical of *you*, it needs something to compare with. So the model also writes every message the way an **average person** would have put it.
Whatever you both do is ordinary. Whatever only you do is you.

| Layer | Example | How it is learned | How it is applied |
|---|---|---|---|
| **Look** | small letters, no full stop, `u` for `you`, 🔥 | counted by code | by code, after the reply is written, exactly as often as you do it |
| **Words** | `ngl`, `you feel me` (at the end), `noted` as a whole reply, never `please` | you compared with the average person: single words and phrases of up to five | the card shows each one the way you use it, dice decide how often |
| **Ways** | "tests an explanation with a counterexample" | understood by the model, proven by bets | the card |

## What happens when

**Before every reply** the model gets a short card about you: look, words, proven ways and five typical messages of yours. In between, one line is enough.
**After the reply is written**, code gives it your look: capitals, end marks, emojis, habitual spellings. Numbers, links, code, quotes and file names are never touched,
and if a check finds any other change, the reply goes out as it was.

**Once a day**, a few quiet minutes after a chat, comes one round of learning (about 8 short model calls, 15 to 20 seconds on one RTX 3090). In the first days after every chat:

1. **Average.** What would an average person have written instead? And what would they have sent in the same situation?
2. **Test.** The twin rewrites the average versions with what it knew *before*. A small classifier that knows your older messages says how much that sounds like you:
   0 % is the average person, 100 % is you, more is a parody. The result turns the volume: overdone means fewer of your words next time, too tame means more.
   New favourite words are sorted once: a manner of speaking (`you feel me`) may appear in answers, a way of asking (`can u`) may not, it would change what the answer says.
3. **Bets.** Your real messages and the average ones are shuffled. The model marks where each trait shows, without knowing which is which.
4. **Points.** Won bets add up to 1 point, lost ones cost up to 1, a round without any sign costs 0.4, and every round costs 3 %. From 2 points on two different days a trait is used, below 1 it is forgotten.
5. **New traits.** What did you do that the average person did not? At most three new ones, starting at 0 points. Whatever could make an answer wrong, vague or invented is thrown out at once:
   a trait may shape the manner of an answer, never its content.

Forgetting needs no calendar: old messages count less and less (half after 80 messages for the look, 120 for words), and a habit you drop is gone after one to three weeks of chatting, depending on how well proven it was.

At the first start it reads your older direct messages once from Hermes' own archive, so you don't start from zero.

## Install

```bash
hermes plugins install michaelzm/carbon-twin --enable      # then restart Hermes
```

Settings in `~/.hermes/config.yaml`, all optional:

```yaml
plugins:
  entries:
    carbon-twin:
      settings:
        platforms: [signal]      # where it learns and writes, e.g. [signal, telegram]
        language: auto           # auto, en or de: language of /twin and of the traits
        quiet_minutes: 3         # how long the chat has to be quiet before it learns
        read_archive: true       # learn from older messages at the first start
```

You need Hermes 1.0.3 or newer and any model that can answer in JSON. No packages, no extra service, no second model.

## /twin

| | |
|---|---|
| `/twin` | what it knows: likeness, look, words, proven ways, what it forgot last |
| `/twin off` · `light` · `full` | off (keeps learning) · only words and manner, normal spelling · everything |
| `/twin forget 2` · `forget kinda` | drops way 2, or that word, and never learns it again |
| `/twin learn` | learn at the next quiet moment instead of once a day |
| `/twin card` | the card exactly as the model gets it |
| `/twin delete yes` | deletes everything about you |

German works too: `aus`, `leicht`, `voll`, `vergiss 2`, `lernen`, `karte`, `löschen ja`.

## What it learns from, and what not

Only your own messages in direct chats. Voice notes count for words and ways, but not for the look: their capitals and commas come from the speech recogniser.
Left out: quotes, commands, pasted or very long text, code, links, picture descriptions, group chats, scheduled jobs, sub-agents.
Every sender has their own profile. Someone else writing to your agent neither sees your twin nor changes it.

Traits about health, religion, politics, origin or relationships are not written down. Messages with passwords, codes, long numbers or links never become examples.

**Privacy.** One SQLite file, readable only by the user Hermes runs as, in `<HERMES_HOME>/plugin-data/…carbon-twin…/twin.db`: your last 800 messages, their average versions, traits and rounds.
The sender is stored as a hash. Nothing is sent anywhere except to the model you already use for the chat. If that model runs in a cloud, the card goes there too.

## Does it work?

Tested on twelve strangers who have nothing to do with this project: frequent writers from the open WildChat data (8 English, 4 German), 48 to 168 of their messages each, learned in 2 to 7 rounds with Muse Glimmer 1.5 on one RTX 3090.

| Question | Result |
|---|---|
| **Does it hit the style?** The twin rewrites the average versions, the classifier compares (0 % = average person, 100 % = the real one) | Median 99 % over 36 tests, 26 of them between 80 and 120 %. In a person's first test it is 29 points off on average, in the last one 17 |
| **Do the facts survive?** Six questions with made-up facts: weather, backup, printer, heating, medicine, train | None of 192 facts lost across the twelve twins |
| **Can you tell whose twin it is?** One reply from a person's own twin, one from another person's | A classifier that counts look and words: 111 of 144 right, half would be chance. A model as a blind judge: 44 of 72, only a little better than guessing |
| **What does it cost?** | 0.1 s before the first reply of a chat, 5 to 18 ms before later ones. About 8 short model calls per round of learning |

What these numbers also say: after so few messages the look and the words carry almost everything. Of 131 proposed **ways** only two had proven themselves by then, they need weeks, not days. And one of the twelve writes so much like the average person that there was nothing to measure.

## Limits

- It copies how you write *to an assistant*, because that is all it sees. How you write to friends may differ.
- It needs material: about 20 typed messages for the look, 40 for words, and some days for ways.
- Ways are the weakest layer. The model has to notice them, and most ideas do not survive the bets. That is intended.
- Typing mistakes are not copied, only spellings you use on purpose or all the time.
- It never adapts facts. If you always exaggerate, the twin may too, but not with real figures.
- Formal texts for others keep a form that suits the occasion.

## Files

| | |
|---|---|
| `engine.py` | when to do what, `/twin` |
| `look.py` | measures the look, finishing touch |
| `wording.py` | your words against the average person's |
| `learn.py` | the learning round: average, test, bets, points, new traits |
| `ear.py` | the classifier behind the likeness |
| `card.py` | the card in English and German |
| `own.py` | which part of a message is really yours |
| `store.py`, `archive.py` | the file, and the first import from Hermes' archive |
| `__init__.py`, `plugin.yaml` | the connection to Hermes: three hooks and one command |
| `tests/` | `python3 tests/test_twin.py`, no model needed, made-up people only |

## Where the ideas come from

- Example messages work better than descriptions, and informal writing is the hardest to copy: [Catch Me If You Can? Not Yet](https://arxiv.org/abs/2509.14543)
- Learning a preference from the difference between two versions of a text: [PRELUDE / CIPHER](https://arxiv.org/abs/2404.15269)
- Only keep a trait that comes back, predicts and sets apart: [nuwa-skill](https://github.com/alchaincyf/nuwa-skill). What such projects lack, a measure of likeness and forgetting: [Distilling persons into agents](https://davidlxu.github.io/posts/2026/04/distilling-persons-into-agents)
- Digital twins by retraining the model: [WeClone](https://github.com/xming521/WeClone), [Second Me](https://arxiv.org/abs/2503.08102). Carbon Twin gets by without training.
- Tested on writers from [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) (ODC-BY). None of their texts are in this repository.

MIT license.
