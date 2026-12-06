---
name: pr-simple
description: Explains a pull request or a local branch as simply as possible, mostly with pictures, as one HTML page that opens with a double click. One sentence on what changes, a before and after picture, who takes part, a big diagram of the whole path, a picture story of the steps with real values, one value followed from start to end, what can go wrong, what is still missing and a few words to know. For someone who has no time or background for the full walkthrough. Uses the pr-review setup and reuses a pr-walkthrough's data when there is one. Use when the user runs /pr-simple, asks to explain a PR "za glupane", "najjednostavnije", "sa slikicama", "kao djetetu", or says the walkthrough is too much.
---

# PR simple: the PR in pictures

- `/pr-simple [repo] <number>`: a pull request.
- `/pr-simple grana [<branch>]`: a local branch before its pull request exists (the current branch when none is named).

This is not a review and not the walkthrough. No findings, no code panels, no comments to post. The goal: someone who never saw the code can explain to a colleague what the PR does after two minutes on the page.

Write in the language the user writes in; the page's labels are Croatian, as in `template.html`.

## Output

- `<reviewsDir>\<repo>-<n>.simple.html`, one self-contained file: inline CSS and SVG, no scripts, no files next to it, nothing loaded from the internet.
- `reviewsDir` and `<n>` are the same as `pr-walkthrough` uses (section Output and Branch without a PR there). Never inside a repo.

## 1. Gather the facts

1. A walkthrough for this head already exists (`<reviewsDir>\<repo>-<n>.walkthrough\` with `meta.json` for the same head): read its `flow.json` (the path with real values and the failure paths), `parts\header.html`, `parts\footer.html` and `harvest.json`. They are already checked against the code; reuse them instead of gathering again.
2. Otherwise gather and understand the PR as `pr-walkthrough` sections 1 and 2 say: harvest, the ticket, the diff, the code around it. Read the PR's tests and data files for real values.
3. Also read what the user and you found in this conversation (open questions, what is blocked, decisions), because that often is the most important part for this reader.

Every value on the page is real: from a run, a test, a data file or the code. An invented value is marked `primjer` with the `src` badge, and only when nothing real exists.

## 2. Write the page

Copy `template.html` (next to this file) and replace its invented example. Keep its CSS and icon set as they are, so every page looks the same.

Under the hero the page has three tabs (CSS only, no scripts), each going one level deeper into the same PR. The reader starts at 1 and goes deeper only when they want to.

### Tab 1: Jednostavno

For someone who knows nothing. The sections, in this order (from the second one on, the page numbers them):

1. **U jednoj rečenici** (`.hero`): what the PR does, at most 15 words, in words of the real world (the car, the customer, the production line), plus one line on who notices it.
2. **Od nule: o čemu se radi** (`.zero`): two to four picture cards that explain the world the PR lives in to someone who knows nothing about it: what the thing is, what it does, what it needs. Example for an invoice PR: "the shop issues an invoice for every sale", "the customer wants it by email", "someone must turn it into a PDF". Only after this may the page use those words.
3. **Prije i sad** (`.ba`): two cards, each a picture and two or three sentences with the same concrete case. Say who does what: which program, where it runs, what it did not do before and what it does now.
4. **Tko sudjeluje** (`.cast`): the actors, at most six, each an icon, its name as people in the team say it, and one line on what it is in everyday words. Mark the one the PR adds or the one that is only temporary (`.new`, `.temp`).
5. **Cijeli put na jednoj slici** (`.map`): one SVG with the actors as boxes and numbered arrows, a label of two or three words on each arrow. At most seven boxes and ten arrows. Something temporary or missing is dashed and red. When the steps happen at different times (once when something is set up, once per car or order, all the time afterwards), draw each time as its own band (`svg .band`, `.b2`, `.b3`) with a label that says when and how often, so the reader sees what runs once and what runs always, and who is no longer involved afterwards.
6. **Korak po korak** (`.strip`): four to eight panels, each a small picture (icon → arrow → icon), a short title, one sentence and at most two real values as chips with their `src` badge.
7. **Jedan primjer do kraja** (`.chain`, optional `.bytes`): one real value followed through every change until it reaches its end (a name becomes an address becomes bytes becomes a write). Show bytes or slots as a grid when the PR builds a byte layout.
8. **Kad nešto pođe po zlu** (`.fails`): one card per way it fails that the code handles, at most four: what happens, the real message, what is or is not changed. Mark the ones that happen today with today's data (`.today`).
9. **Što još fali** (`.todo`, only when something is open): a checklist with `gotovo`, `fali` or `pitanje` per line, each in one sentence, with whom to ask.
10. **Riječi koje trebaš znati** (`.words`): at most seven terms the page uses, each one line in everyday words.
11. **Gdje je to u kodu** (`.code`): at most four `file:line` lines with one human sentence each, small, at the bottom.

### Tab 2: Malo dublje

Still plain words and pictures, but more detail, for someone who wants to understand how it really works. Pick what the PR needs, in this order:

1. **Kada se što događa** (`.tl`): the phases from the map as a timeline: when, how often, who starts it, and when it has to be repeated.
2. **Kako izgledaju podaci**: a real sample of the data the PR reads or sends, shown as a readable table (`table.t`), with a sentence on where it comes from.
3. **Što se točno mijenja**: a table of every thing that is written, sent or stored, and what is left untouched (`tr.off`).
4. **Gdje se provjerava**: every check, where it runs and what it stops, as a picture or table.
5. **Što vidi korisnik ili operater**: the real texts on the screen and in the report, from the code.
6. **Puštanje u rad**: order of deployment, what must be updated first, migrations, settings.

### Tab 3: Do kraja

For a developer who will review or continue the work. Code names are allowed here, always with a human sentence next to them:

1. **Kod po slojevima**: a table of the changed files by area, each with what it does.
2. **Ugovor**: the endpoint, message or file format with a real sample (`pre.snip`), serialized as the app really does it.
3. **Ključni kod**: three to five short snippets copied from git (never retyped), each with the file and line and one sentence.
4. **Pravila i rubni slučajevi** (`.say` or a table): every limit, exception and message the code has.
5. **Testovi**: which test covers what, in one sentence each.
6. A link to the walkthrough page when there is one in the same folder.

## Rules for simple

- Write for someone who knows nothing about the project or its domain. Every name (a program, a device, a term) is explained in plain words the first time it appears, before it is used on its own.
- Every icon in every picture has a caption under it (`svg .cap`) saying what it is ("aplikacija na blagajni", "server za račune"). A picture without captions does not explain anything.
- Sentences of at most 15 words. One idea per panel, card or line.
- In tabs 1 and 2, no class, method or field names in the text. They appear only in "Gdje je to u kodu", or in `<code>` right next to a human description. Tab 3 may use them, each with a human sentence.
- Say what a thing is, not what the code calls it: "laptop na liniji koji programira auto", not "Runner".
- Pictures show the real things (a laptop, a server, the car's computer, a file), drawn with the template's icons. No invented metaphors; at most one everyday comparison on the whole page, and only when it really helps.
- Numbers only when they tell the reader something (10 ms, 5 of 272 signals). No commit hashes, build numbers or test counts.
- Every diagram reads left to right or top to bottom, with numbers in the order things happen.
- Colours mean one thing each, as the template's legend says: blue the normal path, green what the PR adds, red dashed temporary or missing, grey not touched.

## 3. Check and show

- Before showing it, check every value and `file:line` on the page against the code at the head (`git show <head>:<file>`), and every claim against the facts from step 1.
- Open the page in the browser the user's rules name, read the console (no errors) and look at a screenshot: no text runs out of its box, no arrow points at the wrong box, nothing overlaps. A page served from a temporary `python -I -m http.server --bind 127.0.0.1` works where `file://` does not; stop the server afterwards.
- Then show it the way the user's rules say documents are shown.

## 4. After

In the chat: the one sentence from the hero, the page path, and an offer to go deeper into any panel or to make the full walkthrough.

## Never

- Post anything anywhere, or publish the page, unless the user asks.
- Check out a branch in the user's working tree.
- Present a guess as fact: what the code does not show goes to "Što još fali" as a question.
- Put the user's own name, e-mail or accounts into the page.
