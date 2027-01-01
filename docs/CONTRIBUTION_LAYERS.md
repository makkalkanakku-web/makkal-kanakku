# Who can help, and with what

Status: agreed by the owner, 31 December 2026. **Not switched on yet.** No expert has read anything yet, and nobody has been contacted. This is not legal advice.

## The idea

**Nobody approves the website. Each person answers one small question about one thing, in the field they know.**

"Does 24 districts match page 3 of the order?" is a safe question. "Is this website correct?" is not: nobody can answer it, and a yes would mislead people.

```
 1 EVERYONE        finds what is wrong or missing          → needs only a link to an official paper
 2 EXPERTS         each answers one question in their field → figures · language · subject · law · security
 3 MACHINE CHECKS  stop what must never enter               → no source, personal details, badly filled form
 4 A PERSON        opens the source and approves            → never the person who sent it
 5 THE OWNER       presses Publish                          → each time
```

A layer can stop a change. No layer can skip the one after it.

## Each profession has its own work

| Who | The question they answer | What they never do |
|---|---|---|
| Anyone | What is wrong or missing here? | Send a complaint, a name or a phone number |
| Accountants, retired auditors, statisticians | Does this figure match the printed page? Is it compared fairly? | Judge why money was not spent |
| Tamil teachers, editors, translators | Does the Tamil say the same thing, simply? | Change a figure |
| Engineers, doctors, teachers, farmers, transport workers | Does this explanation make sense in real life? What is missing? | Speak for their employer, or use a patient's or pupil's details |
| Advocates and law teachers | Does the wording go further than the source? Are the rights and routes stated correctly? | Give advice to readers, or let the site advertise them |
| Retired judges | Is the way we decide fair to everyone we mention? | Give a verdict on a case, a person or a government |
| Security and code people | Can this harm a visitor or be broken? | Publish a hole before it is fixed |
| Government offices | What is the office's answer? | Send a paper that is not already public |

## Judges, lawyers and officials

- **Serving judges and officials:** please do not review as a person. An office may reply as an office.
- **Retired judges** may comment on whether our rules are fair, not on a case, a person or a government.
- **Advocates** may check wording. We show no photo, phone or firm, and a name only if they ask.
- **Legal worries** go through `SECURITY.md`, never in public.

## How a reading stays honest

Each reading is a small file in `data/readings/`, checked by `scripts/readings.py`.

1. **It points at one thing**, such as one figure. It cannot cover a whole page by accident.
2. **It carries that thing's fingerprint.** If the figure changes later, the reading stops counting by itself.
3. **It says who gains.** Every reader writes "none" or names their link: employer, party, client or money.
4. **"No" is as welcome as "yes".** Disagreement is kept, not hidden. If two experts disagree, the page says so.
5. **It cannot be a seal.** The check refuses words such as "certified", "guaranteed" or "approved by a judge".

What a visitor could see one day: *"Read by 2 people: figures, Tamil. Last read 14 January."* Until then the site says no person has checked it. Never show a count that is not true.

## What the machine checks stop

- a changed figure without a source link, or without the tick that the sender opened it
- a mobile number, a private email or an Aadhaar-like number
- a badly formed reading, or a public "no" from a law reader
- a deleted or rewritten past figure in the registry

They also point out strong words such as "fraud" or "ஊழல்", so that a law reader sees them. They cannot tell whether a figure is true. Only a person who opens the source can.

## If something goes wrong

1. **Doubt about a person's reputation or privacy:** take the line down first, then check.
2. **Wrong figure:** correct it in the open, with the old value, the new value and the date.
3. **Reader with a hidden link:** their readings stop counting, and the things they read are read again.
4. **Someone sends many fake changes:** nothing enters without a person. Close the door to new senders for a while.

## The order to open it

1. **First:** a lawyer, one figure checker and one Tamil reader. We planned this before launch. The site and the code opened on 31 December 2026 and 1 January 2027 without them, so we are still looking for all three.
2. **At launch:** the "wrong or missing" form only.
3. **After about a month of handling those well:** expert readings, one field at a time. Water or accounts first.
4. **Later:** office replies, then the fairness panel.

Opening everything on day one would bring more messages than one owner can answer, and unanswered corrections lose trust.

## Sources

- [Fact-checkers' code: open corrections](https://ifcncodeofprinciples.poynter.org/the-commitments)

