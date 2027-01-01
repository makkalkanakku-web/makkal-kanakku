# Live data, and a way for people to report: a proposal

Written 1 January 2027, with AI. **Nothing here is switched on.** It is a plan to argue with. Each step needs the owner's own yes.

## The idea in one minute

Today the site shows what official papers said last month or last year. It cannot show what happened this morning, and a person cannot add "it is the same here".

We propose two small additions:

1. **For people:** one tap to say "the water did not come", then straight on to the office that must act, and later one question: "Is it fixed?"
2. **For the Chief Minister:** one page, readable in a minute, that says what changed, what people are saying, and which office can answer.

We do not become a complaint office. The government already has one. We help people reach it, and we show the pattern.

## What "live" can honestly mean

We opened some public pages on 1 January 2027 to see what is really there.

| What | What we found | Can we use it? |
|---|---|---|
| [Planned power cuts](http://www.tnebltd.gov.in:8080/outages/viewshutdown.xhtml) | Opens, but asks the reader to type letters from a picture | **Link only.** We do not get around such checks |
| Electricity complaints by circle | The company's [site](https://www.tnpdcl.org/en/tnpdcl/) lists two pages. Both gave "not found" | No. It is worth asking for them back |
| [Electricity service record](https://www.tnebltd.gov.in/CirLop/lopselhalftan.xhtml) | Opens. The newest half-year in the list ends in March 2025 | Yes, as history. Not live |
| [Dam levels](https://agritech.tnau.ac.in/water_level.html) | An agricultural university page opens and points to daily figures. We have not read those figures or the reuse terms | Perhaps. Check first |
| [Market prices for crops](https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi) | A national daily list. We have not confirmed automatic access or its terms | Perhaps. Check first |
| The complaint helpline, 1100 | Its [public page](https://cmhelpline.tnega.org/) opens. We found no public count of complaints on it | No. **This is the most useful number to ask for** |
| State money, each month | The auditor's monthly report, already on this site | Yes. Monthly, never "live" |

So there is little live public data today. We should say so, not hide it behind moving numbers.

**Three speeds, always labelled:**

| Speed | Example | Who checks | What the reader sees |
|---|---|---|---|
| Slow | Accounts, audit reports | A person opens the paper | "Up to November 2026" |
| Daily | Dam level, crop price | A machine checks date, unit and range. A person checks the reader script | "Read by a machine today at 9:00" |
| Now | People's taps | A robot check and limits | "42 answers this week. Not a survey" |

If a daily source stops, the page shows the last figure **with its date** and says the source did not answer. It never shows an old figure as today's.

## How a report would travel

```
  PERSON                          OUR SITE                       GOVERNMENT
  picks village and problem
        |
  taps "It is the same here" ---> adds 1 to a count
        |                         (village, problem, day. Nothing else)
        v
  gets the letter and the right number ------------------------> office, 1100, WhatsApp
        |                                                         gives a complaint number
  keeps that number ON THEIR OWN PHONE
        |
  comes back: "Is it fixed?" ---> adds 1 to "fixed" or "not yet"
                                  |
                                  v
                       one page for the Chief Minister
                       one public file any office can read
                                  |
                                  v
                       an office's reply, shown beside the count
```

**What we keep:** village, problem, day, Yes or No. **What we never ask for:** name, phone, address, photo, or free words. What we do not hold cannot leak.

Much of this exists. `service/answers.mjs` already counts one question, about water, and hides counts below 10. It is off. The proposal is to add more problems to the same small program, not to build a second one.

## The page for the Chief Minister

Five blocks, in this order. Each has a date, a source and an office.

1. **What changed since last week.** New papers, new figures, promises that moved.
2. **What people are saying.** "Water: 310 answers from 14 villages this week. 190 said it did not come." *(Made-up numbers, to show the shape.)*
3. **Is it getting fixed?** Of the people who came back, how many said yes.
4. **Waiting longest.** Questions with no public answer yet, oldest first, each with the office that can answer.
5. **Good news.** What was finished, with proof.

Rules for this page:
- It counts **answers**, never "complaints" or "votes".
- No village, officer or party is ranked.
- "We found no public reply" is allowed. "They did nothing" is not.
- It prints on one sheet, because that is how files move in an office.

**How it could reach the office:** the page is public, and a plain file (`/api/today.json`) lets a government system read the same counts with no login. Showing it to the office is a separate step, for a person to take. The site contacts nobody by itself.

## Ideas, ranked

Ranked by help to people against risk and work.

**First: no server, no new data about anyone**

1. **Village meeting sheet.** One printed page for the Grama Sabha: homes with and without a tap, three questions to ask, and space to write the answer.
2. **My complaint, on my phone.** Save the official complaint number on your own phone. The page counts the days and shows the next office to go to. It can be deleted with one tap.
3. **What changed this month.** For people and for the Chief Minister, made from two releases of our own data.
4. **Helper mode.** Large buttons and read-aloud, for a student or shopkeeper who helps someone else.

**Second: a small server, one question at a time**

5. **"It is the same here."** Start with water, in one district.
6. **"Is it fixed?"** A count that only shows problems makes people tired. An analysis by mySociety, which runs the British site FixMyStreet, found that people whose first report was fixed were [54% more likely to report again](https://www.mysociety.org/2015/03/10/local-government-you-can-shape-your-own-responsible-citizens/).
7. **More problems.** Ration shop, street light, bus, health centre, power cut. One at a time, when the last one works well.

**Third: needs someone else**

8. **One daily figure**, such as dam levels, after its terms are read.
9. **Office replies** beside the count, in the office's own words.
10. **Ask the government to publish** helpline counts by district and department, with no personal details. Rajasthan's [Jan Soochna portal](https://www.deccanherald.com/india/rajasthan-launches-jan-soochna-portal-761200.html) shows that a state can publish a lot without being asked. Reports of [privacy worries](https://thelogicalindian.com/?p=62113) about it show why counts are safer than lists of names.

**Ideas we looked at and do not propose**

| Idea | Why not |
|---|---|
| A box to write the complaint to us | It would hold names, accusations and private details. One volunteer cannot read them all |
| Photo upload | Faces, number plates and places. Someone must look at each one |
| A league table of villages or officers | It shames people and rewards false answers |
| A money counter that moves every second | It would be invented. Accounts come monthly |
| A chatbot that answers in its own words | It can make up a fact. The question box today gives only stored figures |
| Sending complaints to the government for people | The office must be able to reply to the person, so the person must send it |

## What can go wrong

| Danger | What we would do |
|---|---|
| A group taps hundreds of times to make a point | Robot check, a limit for each address, and a count is held when it is larger than the number of homes. None of this is perfect, so we say "answers", never "proof" |
| A neighbour can guess who answered | Counts below 10 stay hidden |
| Places with good phones look worse than places with none | Say it on the page. The same warning was found for [FixMyStreet](https://econpapers.repec.org/RePEc:taf:flgsxx:v:49:y:2023:i:5:p:908-931): reports need care to be fair between areas |
| People think they have complained when they only tapped | The next screen says: "This is not a complaint yet. Send it here." |
| Someone in danger taps and waits | For danger to life, 112 comes first, above everything |
| The count is used in a party fight | Same questions under every government, same page for everyone, no comparison between parties |
| The daily limit is reached | The button says "try tomorrow". The rest of the site does not depend on it |

## How it would be built

```
  plain pages (as today) ----------------------------> visitor
        |  ask for /live/*.json. If nothing comes, the page still works
        v
  small program (Worker) --- counts ---> small database (D1)
        ^
        |  once a day, one source at a time
  reader script --- checks date, unit, range ---> a dated file
```

- **Live figures stay apart.** They go in their own place, never into `data/registry/`. A machine-read figure never becomes `verified`.
- **Off means off.** With no address set, the site makes no call, as today.
- **Cost:** it should fit the free plan at first. Cloudflare's free limits are [100,000 requests a day and 5 timed jobs](https://developers.cloudflare.com/workers/platform/limits/), and [100,000 rows written a day](https://developers.cloudflare.com/d1/platform/pricing/). Over the database limit, [requests fail](https://developers.cloudflare.com/changelog/post/2026-09-01-d1-free-tier-limit-enforcement/) until the next day.
- **Before any of it goes online:** the list in [service/README.md](../service/README.md), and a reading by an Indian lawyer, because "Read this first" says today that the site keeps nothing a visitor types.

## The order we suggest

| Step | What | Go on only if |
|---|---|---|
| 1 | Ideas 1 to 3: meeting sheet, my complaint, what changed | People can use them without help |
| 2 | Water question on, in **one district**, for one month | Answers look honest, nothing private is kept, the page stays quick |
| 3 | "Is it fixed?" and the Chief Minister's page with real counts | At least 10 answers each in several villages |
| 4 | More problems, more districts, one daily figure | One volunteer can still keep up |
| 5 | Office replies, and the request for helpline counts | An office wants to take part |

## Questions for the owner

1. Is step 1 right to build first?
2. Which district should try the water question?
3. Who is the second person who can switch it off if the owner is away?

Have a better idea, or see a danger we missed? Write to admin@makkalkanakku.org.
