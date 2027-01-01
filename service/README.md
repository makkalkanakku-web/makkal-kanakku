# People's answers about water

One question on village pages: "Did water come to your home this week?" It is asked only where the government record says every home has a tap.

**It is off.** The built site has no answers address, so it shows no count, saves nothing and calls nothing.

Try it on one computer, after `python3 scripts/build.py`:

```bash
node service/local.mjs
```

Then open http://localhost:8794/village/. Answers go to `../answers-local/`, outside this repository. Never commit them.

## What is kept

The village, the day, and how many said Yes or No. No address, name, time of day, hamlet or words. One mark on the visitor's own device stops a second count within 7 days; it can be got round, so call these answers, never votes or a survey.

Fewer than 10 answers: the count is hidden. More answers than homes: hidden.

## Before it goes online (each needs the owner's yes)

1. A Cloudflare account with two-step login, a D1 database made from `TABLES` in `answers.mjs`, and this file as a Worker at `/answers` on the site's own address.
2. The robot check (Turnstile). The service refuses every answer until `TURNSTILE_SECRET` is set. The page does not yet send a check: add it and try it with a real key.
3. A rate limit bound as `LIMIT`. Keep it loose: many phones share one address.
4. Put `answers: "/answers"` in the page's `__SITE__`. `local.mjs` does this only as it serves a page.
5. Change "Read this first" and the footer to say that a tapped answer is counted, and have the wording checked by a lawyer.
6. Turn off request logs, or keep them short.

The service answers 503 ("not working now") until the `LIMIT` store is connected. This stops it from running without a limit on how many answers one address can send.
