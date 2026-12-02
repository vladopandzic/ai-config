---
name: project-tour
description: Explains a whole project to someone new to it, as one interactive HTML page built on the pr-walkthrough page and tools. Tells in plain words what the system does and for whom, shows the architecture as zoom levels from the story down to the code, a data flow with real values, a short tour of the key places in the code, a glossary of the domain, and what was worked on recently (tasks from the tracker, merged pull requests). Every view can be asked about through the local helper ("Pitaj AI"). Claude only reads; nothing is published. Uses the pr-review setup (repo list, local clones, repo notes). Use when the user runs /project-tour, asks to explain a project, its architecture or domain, or what has been done on it lately.
---

# Project tour

- `/project-tour <repo>`: the whole tour; refreshes an existing page when the base branch moved on.
- `/project-tour <repo> <area>`: the same page, with the tour, zoom and flow concentrated on one part of the app (for example "raspored potrošnje"); the overview stays short.
- `/project-tour <repo> nedavno`: only refresh the Nedavno view (tracker + git), without rewriting the rest.

The page is the pr-walkthrough page in project mode (`pr_meta.py ... projekt`): no PR card, discussion or comments; it opens with "Kreni odavde" and adds the Nedavno view. Everything in `..\pr-walkthrough\SKILL.md` about writing for the user, panels, zoom, flow and checking applies; this file says only what differs. Write in the language the user writes in; the page's labels are Croatian.

## Output

- Folder: `pwsh -NoProfile -File <pr-review>\scripts\artifact-dir.ps1 -Repo <repo> -Key projekt -Title "Upoznaj projekt"` (`<dir>` below). Page: `<dir>\<repo>-projekt.tour.html`; data: `<dir>\tour\` (`<data>` below). The local clone comes from the pr-review config.
- Never inside a repo.

## 1. Gather

1. `head` = the remote base branch (fetch first, e.g. `origin/develop`); base = head. Read files with `git show <head>:<path>`; the user's checkout stays as it is.
2. The repo's own docs first: `CLAUDE.md`/`AGENTS.md` and what they link (`docs/agents/*`, per-project `CLAUDE.md`). When they are only on another branch, find them with `git log --all --oneline -- CLAUDE.md` and read them from there. Then the repo notes (`repos\<repo>.md`).
3. Recent work: merged pull requests on the base branch (`git log --merges`, and the commits of each, with the files they changed most) and the tracker's tickets updated in the last ~90 days, when a tracker connector is available. Without one, say in one line that tickets were not read.
4. Read the code enough to answer for yourself: what the system decides or produces, for whom; the main areas; for each area where it starts (page, job, message) and which path it takes; the domain terms a capable developer would not know; where newcomers get hurt (time zones, units, slot sizes, caches, background jobs, configuration modes). For a big repo, give the reading to one subagent with a precise brief (areas, call chains with `file:line` at `<head>`, glossary, real values from tests) and check its references yourself.

## 2. Write

The same files as pr-walkthrough, with project content:

- `parts\title.txt`: `Upoznaj projekt: <name>`.
- `parts\header.html`: `<h1>` what the system is in five to eight words, `<p class="lead">` one or two sentences with a concrete example (what goes in, what the system decides, what the user sees).
- `parts\footer.html`: **Zašto postoji** (the problem and who has it), **Primjer** (one concrete before → after in two `.card` blocks, e.g. a day without and with the system), **Na što paziti** (traps for a newcomer, each with a `<code>` file and line), **Pojmovnik** (`<dl>`, 15 to 25 terms, plain sentence each), **Otvorena pitanja** (what the code and docs do not answer).
- `parts\iza.html`: the system as at most seven boxes (users, the app, background jobs, database, external services, devices) with verbs on the arrows.
- `zoom.json`: required. Levels Priča → Područja → Tok poziva → Slojevi → Arhitektura → Kod; five to eight areas, at least one scenario each, every step checked against `git show <head>:<file>`.
- `flow.json`: the one path that matters most, with real values (tests, test data, a throwaway run); `flow_check.py` as in pr-walkthrough.
- `code-spec.json` + `lanes.json`: "Tura kroz kod", one lane per kind of start (a user action, a background job, a device message), four to eight stops in all.
- `outline.json`: `_story` and a role for every key file; this is what "Pitaj AI" gets as its map of the project.
- `recent.json`: the Nedavno view, newest first, at most ~15 items:
  `[{"key": "ABC-52" | "PR #20", "title": "<in plain words>", "status": "<as the tracker says>", "state": "progress" | "review" | "done" | "todo", "when": "<month or range>", "area": "<area name from zoom>", "summary": "<two to four sentences: what and why, what it changed for the user>", "files": ["<paths at head>"], "links": [{"label", "url"}]}]`
  Join a ticket with its pull request into one item. Check every path exists at `<head>`. Never put people's emails or customer and plant identifiers in it.

## 3. Build

```powershell
$T = "<pr-walkthrough tools>"; $D = "<data>"; $R = "<localPath>"; $H = "<head sha>"
python -I $T\code_panels.py $D\code-spec.json $D\code-panels.json
python -I $T\make_page.py $T\reference-template.html $D\parts $D\page-template.html
python -I $T\pr_meta.py $R auto projekt $H $H $D\meta.json $D\code-panels.json
python -I $T\pr_sources.py $R $H $H $D\code-panels.json $D\sources.json
python -I $T\x\<repo>-projekt.tour.html CODE=$D\code-panels.json SOURCES=$D\sources.json OUTLINE=$D\outline.json LANES=$D\lanes.json META=$D\meta.json ZOOM=$D\zoom.json FLOW=$D\flow.json RECENT=$D\recent.json
```

No harvest, topics, status, discussion, findings or DB for a project tour. Leave out a `NAME=` whose file does not exist.

## 4. Check and show

As in pr-walkthrough section 6, served by the helper (`ask_server.py --pages <reviews dir>`) so "Pitaj AI" works: no console errors; "Kreni odavde" opens each view; Zoom, Tok podataka, Tura kroz kod, Nedavno and a code panel show content; one question in Nedavno gets an answer. Show the page the way the user's rules say.

## 5. After

- In the chat: the page path, the story in one sentence and an offer to go deeper into any area.
- What the tour taught that the repo's own docs do not say (a term, a step of the flow, a trap): propose adding it to the repo's docs (`docs/agents/*` or its `CLAUDE.md`), on a yes commit it on the branch where those docs live without switching the user's checkout, and do not push. Terms for the user only go to `repos\<repo>.md`.
