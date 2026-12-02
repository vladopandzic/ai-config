---
name: pr-walkthrough
description: Walks the user through someone else's pull request so they understand it before reviewing it, as one self-contained HTML page. Explains in plain words what problem it solves and what changes before and after, takes a short tour of the few places in the code that matter in reading order, explains the domain terms and points at where the risk is; the page also shows every changed file with the diff, what kinds of things the PR touches, the PR's status and discussion, and pr-review findings when there are any. Also works on a local branch before its pull request exists. Claude only reads; the page's send button posts the user's own comments to GitHub or Bitbucket when the user picks them and clicks Send. Uses the pr-review setup (repo list, local clones, repo notes). Use when the user runs /pr-walkthrough, asks what a PR does or to explain a PR, or asks to refresh or update an existing walkthrough page.
---

# PR walkthrough

- `/pr-walkthrough [repo] <number>`: the whole PR; when there is an earlier page and the PR moved on since, only what changed (see Refresh).
- `/pr-walkthrough [repo] <number> refresh` (or `osvježi`): the same as without it, written out for when the user wants to bring an existing page up to date.
- `/pr-walkthrough [repo] <number> full`: the whole PR again.
- `bez ekrana` after the number: no app run, the page has no Ekrani tab.
- `bez reviewa` after the number: do not run `pr-review` when its findings are missing (see section 5).
- `odgovori` after the number: only the second round, what the author answered to the user's review (see Second round).
- `auto` at the end: an unattended run started by a tray app (`claude -p`); see Second round.
- `/pr-walkthrough grana [<branch>]`: a local branch before its pull request exists (see Branch without a PR).

It needs the `pr-review` setup: the repo list in `config.local.ps1` (`/pr-review postavi` writes it), local clones, and the optional repo notes `repos\<repo>.md`. Tools: git, Python 3.11 or newer, PowerShell 7. Write in the language the user writes in; the page's own labels are Croatian.

This is not a review. No findings of your own, no comments to post, no tests. The app runs only through `verify-app`, for the Ekrani tab (section 4). The goal is that after reading the page the user can explain the PR to someone else.

The tools are in `tools\` next to this file (`<tools>` below). Run Python with `python -I`.

## Output

- The page: `<reviewsDir>\<repo>-<n>.walkthrough.html`, one file that works with a double click and can be sent to a colleague.
- Its data: `<reviewsDir>\<repo>-<n>.walkthrough\` (`<data>` below): the hand-written parts and the JSON the tools make, so the page can be rebuilt and refreshed.
- Screenshots: `<reviewsDir>\verify\`, written by `verify-app` (section 4).
- Never inside a repo. `reviewsDir` comes from the harvest.

## 1. Gather

1. Harvest as `pr-review` does, and stop with its message if it returns `{error}`:
   `pwsh -NoProfile -File "$HOME/.claude/skills/pr-review/scripts/pr-harvest.ps1" -Repo <repo> -Pr <n> -ScratchDir "<scratchpad>"`
   Save its JSON as `<data>\harvest.json` (UTF-8). Run it from PowerShell; from Bash its output can come back empty.
2. Fetch the PR branch without checking it out: `git -C <localPath> fetch origin <dest> <fetchSpec>`. This creates the local `pr-<n>`. The harvest has usually fetched it already, with the token for Bitbucket and Azure DevOps; fetch by hand only when `pr-<n>` is missing, because a plain fetch over HTTPS wants a login the machine often does not have. Read files with `git show pr-<n>:<path>`; the user's checkout stays on its own branch.
3. `head` = `git rev-parse pr-<n>`, `base` = `git merge-base origin/<dest> pr-<n>` (full shas).
4. The ticket, if `ticketKey` is set and a tracker connector is available. Without it, say in one line that the ticket was not read.
5. The repo notes (`notesPath`), especially their `## Terms` section.
6. An earlier page: `<data>\meta.json` holds the head it was built for. Same head → only refresh status, discussion and findings (steps 4 and 5). Different head and not `full` → Refresh below.
7. The user already reviewed the PR and the author answered or pushed since: also do the Second round below.

## 2. Understand before writing

Read the whole diff (`diffPath` from the harvest) and enough of the surrounding code to answer, for yourself:

- What did the code do before, and what does it do now? Which user, device or process notices the difference?
- Where does the change start (an endpoint, a UI event, a job, a message) and which path does it take?
- Which three to five places carry the actual idea? Renames, formatting, generated files and plumbing are not among them.
- Which terms would a capable developer new to this domain not know?
- Where can it break: shared state, concurrency, transactions and locks, migrations, error paths, external calls, time zones?

If something stays unclear after reading the code, it becomes a question for the author, not a guess.

## 3. Write the human parts

Everything here is short and in plain words; a class or file name appears only in `<code>` next to a human description. `tools\reference-template.html` shows every part filled with an invented example: copy its structure and classes, not its content.

`<data>\parts\`:
- `title.txt`: `PR walkthrough: <what the PR does in a few words>`.
- `header.html`: the `<header class="pr-head">` block with `<h1>` (what the PR does, five to eight words), `<p class="lead">` (one or two sentences with a concrete before → after) and `.pr-card-extra` (scope in one line: files, migrations, packages, tests). Branch, author, approvals, CI and the merge verdict are computed from the data; do not write them.
- `footer.html`, in this order:
  1. **Zašto**: the problem, from the ticket and the code. When the title is all there is, say what the code shows.
  2. **Prije i poslije**: one concrete example of behaviour in two `.card` blocks, for example "the operator pressed Stop and the step kept running until it finished → now it stops within a second and the result is marked Cancelled".
  3. **Na što paziti**: one to three `.watch` items where a mistake would hurt, each with the reason, a `<code>` file name and line, and a question for the author. The most important one is `li.top` with `<span class="tag">najvažnije</span>`. These are pointers for the review, not findings.
  4. **Pojmovnik**: a `<dl>`, one line per term, only the ones this PR needs.
  5. **Otvorena pitanja**: a second `.watch` list with what the code does not answer, phrased so it can be asked to the author as is. Leave it out when there are none.
- `iza.html` (optional): a diagram of at most six boxes with human names and verbs on the arrows, inline SVG as in the reference.

The tour of the code:
- `<data>\code-spec.json`: one panel per stop and per test worth showing (format in the docstring of `code_panels.py`). One to three line ranges of 3 to 20 lines in all, and `notes` = one sentence of at most ten words on the three to seven lines that matter. Code always comes from git; never retype it. `side: "base"` shows code the PR removed.
- `<data>\lanes.json`: the tour itself, shown as "Tura kroz kod". One lane per entry point, in reading order, three to five stops in all (big PRs: at most six, grouped by area):
  `[{"when": "Kad <what starts it>", "icon": "", "once": "<where it runs>", "steps": [{"text": "<what happens>", "panel": "<panel key>", "flag": "warn"?}], "evidence": [{"type": "test" | "note", "text": "...", "panel": "<panel key>"?}]}]`
  `flag: "warn"` marks a stop that belongs to "Na što paziti". Evidence is a test translated into a sentence, or a note on what was only read and not seen.
- `<data>\topics-human.json`: `summary` (one sentence per topic key that needs it, e.g. `tests`), `flags`, `items`, `highlights.tests` (tests as sentences, each with a panel). `{"summary": {}, "flags": {}, "items": [], "highlights": {}}` is valid.
- `<data>\outline.json` (optional): `{"_story": {"sentence": "..."}, "<path>": {"*": "<role of the file>"}}`; it marks key files in the file tree and gives "Pitaj Claude" its context.
- `<data>\zoom.json` (optional, for bigger PRs): the zoom levels from the story down to the code (Priča → Područja → Tok poziva → Slojevi → Arhitektura → Kod). Format:
  `{"layers": [{name, sub}], "classes": {key: {name, short?, file?, where?, layer}}, "areas": [{id, name, sum, classes: [], match: [path prefixes]}], "scenarios": [{id, name, area, steps: [{from, to, label, at: {cls, line, file?}, warn?: <number of a "Na što paziti" item>, note?}]}], "story": {"segments": [[text] | [text, areaId]], "before", "after"}}`.
  Every area needs at least one scenario; check every step's line against `git show <head>:<file>`.
- `<data>\flow.json`: "Tok podataka", one run of the changed code with real values, step by step, so the user sees what happens to the data. Make it for every PR that reads, converts, sends or stores data; leave it out only for a PR that changes text, styling or nothing that runs. Format:
  `{"actors": [{name, kind: "app" | "server" | "store" | "device" | "user" | "ui" | "file", sub}], "scenarios": [{id, kind: "ok" | "fail" | "change", real?: true, name, input, result, steps: [{where: <actor name>, text, carry?, payload?: {title, lang: "json" | "text" | "bytes", body | cells, src, note?, arrow?: false}, chain?: [{k?, v, src?, on?} | {op}], values?: [{k, v, before?, src, note?}], bytes?: {cells: [{v, label?, on?} | {gap: true}], src, note?}, stop?, out?, flag?: "warn", at?: {file, line, side?}}]}]}`
  - The page draws the actors as columns with an icon (`kind`) and one line under the name (`sub`, where it runs), and every step as a numbered dot in its actor's column. `carry` is the two or three words that travel to the next step ("VIN", "A2L", "28 DID-ova"); they sit on the arrow, so give it to every step whose next step is another actor.
  - `payload` is a sample of the message that travels to the next step: the JSON a service returns, the HTTP request, a record from a file, the bytes sent to a device (`cells`, as in `bytes`). Its arrow label becomes a link to it. Make the JSON the real serialised shape: serialise the PR's DTO with the server's own serializer settings in a throwaway program (`src: "run"`), with values from the PR's tests or data, and say in `note` where the values come from. Shorten long ones with `…`. `arrow: false` keeps a sample in its step without linking it from the arrow, for data the step reads rather than sends.
  - `chain` shows one value turning into the next, e.g. signal name → (traži u A2L-u) → address → (big-endian) → bytes; use it whenever a step converts a value, and `values` for plain facts. `on: true` marks the result.
  - Before writing it, read what the repo already says about its flow: its `CLAUDE.md` or `AGENTS.md` and the docs they link (for example `docs/agents/data-flow.md`), at the PR head; when the PR branch is older than those docs, find them with `git log --all --oneline -- CLAUDE.md` and read them from that branch. Then the repo notes. Follow them: who the actors are with their `kind` and `sub`, where the story starts, what messages look like on the wire, where real values come from. When this PR taught you something about the flow that they do not say, or the user corrected the flow, propose adding it to the repo's own data flow doc (the team's agents use it too). Before writing, check every claim with `git grep` against the branch the docs describe (usually the default branch), and mark what only an unmerged PR brings. On a yes, commit it on the branch where those docs live without switching the user's checkout (a temporary `GIT_INDEX_FILE` with `read-tree`, `update-index`, `commit-tree`, `update-ref`), and do not push. Use the repo notes only for a repo without agent docs.
  - Tell the whole story from where a person first touches the feature, in the app's own names: the main path starts there (for example the editor where someone configures it), not in the middle where the changed code happens to run. `input` says in plain words who does what and where before the run starts; `result` says what is true afterwards for the user or the device, not only which method returned.
  - First the main path (`ok`), then every way it fails that the code handles (`fail`). A PR that changes an existing result gets a `change` scenario: the same input, each changed value with `before`.
  - Every value says where it came from in `src`: `run` (the code was run: a test, a throwaway program or the app), `test` (a value in the PR's tests), `data` (a file or record the PR brings or reads: maps, ODX, configuration, rows), `code` (a constant or a calculation read from the code) or `example` (invented; only when nothing real exists, and the page marks it). Prefer `run` and `data`; never show an invented value as a real one.
  - For `run` values, run the PR's tests that cover the step, or a small throwaway program against the PR head in a scratch folder. Never commit it and never touch a shared environment.
  - `out` says in plain words what the step hands to the next one. `stop` ends a failing run with the real message from the code. `real: true` marks a failing path that happens today with today's data. `flag: "warn"` marks a step that belongs to "Na što paziti".
  - Check it with `python -I <tools>\flow_check.py <localPath> <head> <data>\flow.json`, then read every printed line against its step's text.

Before building, print the line of every note and step from `git show <head>:<file>` and check it says what the text claims.

## 4. Ekrani: the app before and after

The Ekrani tab shows the changed screens from the running app, before and after, with the changed parts marked. It is built from `verify-app`'s result in `<reviewsDir>\verify\verify.json`.

- That file exists for this head (`target.head`): use it, do not run the app again.
- It is missing, the PR changes something a user sees (the `screens` topic in `topics.json`, or UI files in the diff) and the repo has a way to run (a `run-*` skill in the repo or a recipe in `verify-app`'s `recipes.local.md`): build and show the page without screens first, then run `verify-app <repo> <n>` and rebuild with them. Tell the user in one line that the screens are on the way.
- It exists for an older head: use it (the page says the screens may be out of date) and offer to run `verify-app` again.
- No way to run the app, no visible change, or `bez ekrana`: no Ekrani tab (delete an old `<data>\parts\ekrani.html`); say why in one line.

A mark on a screenshot opens the code panel of its `file`. Give every file the marks point at a panel in `code-spec.json` (the few lines that draw the marked part), also when it is not a stop of the tour; a mark without a panel cannot be clicked.

## 5. Build

```powershell
$T = "<tools>"; $D = "<data>"; $R = "<localPath>"
python -I $T\code_panels.py $D\code-spec.json $D\code-panels.json
python -I $T\verify_screens.py <reviewsDir>\verify $D\code-panels.json $R <base> <head> $D\parts\ekrani.html   # only with screens (section 4)
python -I $T\make_page.py $T\reference-template.html $D\parts $D\page-template.html
python -I $T\pr_topics.py $R <base> <head> $D\topics.json
python -I $T\pr_packages.py $R <head> $D\topics.json $D\topics-human.json
python -I $T\pr_meta.py $R auto <n> <base> <head> $D\meta.json $D\code-panels.json $D\topics.json
python -I $T\pr_sources.py $R <base> <head> $D\code-panels.json $D\sources.json
python -I $T\pr_status.py $R <base> <head> $D\harvest.json $D\prstatus.json
python -I $T\pr_discussion.py $D\harvest.json $D\discussion.json
python -I $T\pr_db.py $R <base> <head> $D\db.json --no-ai
python -I $T\build_page.py $D\page-template.html <reviewsDir>\<repo>-<n>.walkthrough.html CODE=$D\code-panels.json SOURCES=$D\sources.json OUTLINE=$D\outline.json PRINFO=$D\prstatus.json TOPICS=$D\topics.json HUMAN=$D\topics-human.json LANES=$D\lanes.json META=$D\meta.json DISCUSSION=$D\discussion.json DB=$D\db.json TONE="$HOME\.claude\skills\pr-review\references\ton-komentara.md" [ZOOM=$D\zoom.json] [FLOW=$D\flow.json] [DELTA=$D\delta.json] [FINDINGS=$D\findings.json] [ROUND=$D\round.json]
```

- `pr_topics.py` finds from the diff what the PR touches (migrations, packages, settings, background jobs, external services, permissions, alerts, CI, screens, tests); its rules are for .NET. `pr_packages.py` adds where each changed NuGet package is used and its health from the public NuGet API (only package ids and versions are sent).
- `pr_db.py` builds the "Baza" view only when the PR changes an EF model snapshot. It reads PostgreSQL, SQL Server and SQLite snapshots; when the PR changes several DbContexts, each table name carries its context. Sample rows come only from a local PostgreSQL through the repo's user-secrets, read-only. Without `--no-ai` it asks Claude Code for example rows of tables the local database does not have; leave that to the user.
- `TONE=` puts pr-review's comment tone rules into the page, so "Predloži komentare" writes in the user's voice. The user's corrections to suggested comments go into that file as examples.
- Leave out an optional `NAME=` whose file does not exist; the page then hides that part.

Review findings are the main part of the page: while some are open the page opens on them and its home shows them first; the per-file "Dodatni komentari" are only extra. When no findings file exists for this head and the user did not say `bez reviewa`, run `pr-review <repo> <n>` first (Skill tool) and wait for it, saying in one line that the review runs first. Then, when `<reviewsDir>\<repo>-<pr>.findings.json` exists, copy it to `<data>\findings.json` and pass `FINDINGS=`. A findings file made for an older head still shows, with a note that the lines may have moved.

## 6. Check and show

- The build prints one placeholder per `NAME=`; zero means a wrong name.
- When a browser tool is available, open the page and read the console: no errors, and the dashboard, "Tura kroz kod", "Kod po temama", a code panel and, with screens, the Ekrani images show content. A page served from a temporary `python -I -m http.server --bind 127.0.0.1` works where `file://` does not; stop the server afterwards.
- Show the page the way the user's rules say documents are shown. When `http://127.0.0.1:8799/ping` answers with `"pages": true`, open it through the helper, `http://127.0.0.1:8799/<path of the page inside the reviews folder, with forward slashes>`, so "Pitaj Claude" works without the key; otherwise open the file. Comments and decisions are kept per address, so keep opening a page the same way.

## 7. After

- In the chat: the one-sentence summary, the page path, and an offer to answer questions or go deeper into any stop.
- Terms that are not in the repo notes yet: list them and, on a yes, add them to the `## Terms` section of `repos\<repo>.md` (create the file if missing; git ignores it). The notes then explain the domain better with every PR.

## Review findings format

`pr-review` writes `<reviewsDir>/<repo>-<pr>.findings.json` (UTF-8) next to its manifest:

```json
{ "repo": "<owner>/<repo>", "pr": 42, "head": "<full sha that was reviewed>", "at": "<ISO UTC>",
  "verdict": { "merge": false, "approve": false, "why": "one sentence" },
  "findings": [{ "id": "F1", "manifest": 1, "lens": "bugs", "severity": "high",
    "kind": "inline", "file": "<repo-relative path>", "line": 344, "side": "head",
    "title": "the finding in a few words", "short": "one sentence", "plain": ["step by step, for someone new to the code"], "fix": "…",
    "proof": { "status": "red-test", "text": "the proof in a sentence", "output": "real output, shortened" },
    "blocksApprove": true, "resolved": false, "certainty": "sigurno", "verifier": { "verdict": "potvrđeno", "text": "one sentence" },
    "draft": "the comment text from the manifest, or null" }] }
```

`lens` is the lens file name without `.md`; `severity` high, med or low; `kind` inline or general (general: `file` and `line` null); `side` head or base; `proof.status` red-test, mutant, repro, measured, code (a trace through the code, pr-review's `references/dokaz.md`; `proof.evidence` lists the `file:line @ sha` it read), unverified (low only) or none; `replyTo` (a comment id) when the draft answers an existing thread; `manifest` is the `PR-COMMENT` number or null; `certainty` sigurno (proven and confirmed by pr-review's blind verifier, `references/provjeravac.md`) or pitanje (a question to the author, never a claim); `verifier.verdict` potvrđeno, djelomično or ne mogu odlučiti, or null for a style finding.

## Refresh

When the PR got new commits since the page was built:

1. Fetch again (step 1.2) and harvest again; the new head is `pr-<n>`.
2. `python -I <tools>\delta.py <localPath> <old head> <new head> <data>` writes `<data>\delta.json` (new commits, changed files and hunks, which panels and zoom steps sit on changed code) and moves `code-spec.json`, `zoom.json` and `flow.json` to the new head, keeping `.bak` copies.
3. Write `summary` in `delta.json`: two to six sentences on what is new and why it matters for the review. Fix a tour text only when `stalePanels` or `staleSteps` say it went out of date.
4. Run step 5 again with the new head and `DELTA=<data>\delta.json`. The user's comments and saved answers in the page move with the code.

## Branch without a PR

`/pr-walkthrough grana [<branch>]` makes the same page for a local branch before its pull request exists, for example as a step of `start-task … sam`, so the user sees what was done and why before the pull request is opened.

1. The context comes from git, as `pr-review grana` builds it (its section 0b): the repo is the working folder, the branch is the named one or the current one, `git fetch origin <base branch>`, `base` = `git merge-base origin/<base branch> <branch>`, `head` = `git rev-parse <branch>`, the diff goes into the scratchpad, `ticketKey` comes from the branch name.
2. `reviewsDir` is the task folder: `pwsh -NoProfile -File "$HOME/.claude/skills/pr-review/scripts/artifact-dir.ps1" -Repo <repo> -Key <ticket key, or the branch name>`. `<n>` in Output is the branch name with `/` replaced by `-`.
3. Reuse the `<repo>-<branch>.harvest.json` that `pr-review grana` left in the task folder when its `headSha` is this head; otherwise write one the same way (`pr: null`, `state: ""`, `comments: []`, `ci: []`, `approvals: []`, `source`, `dest` and `author` from git, `title` and `description` from `pr-description.md` in the task folder or from the commit messages). Save it as `<data>\harvest.json`.
4. Screens come from `<reviewsDir>\verify\verify.json`, which `verify-app` wrote into the same task folder, and findings from the `*.findings.json` that `pr-review grana` wrote there; use them as in sections 4 and 5, and do not run `verify-app` again when its `target.head` is this head.
5. Build as in section 5 with `-` instead of the PR number for `pr_meta.py`: the page links to the host's compare view and its title bar says "grana, bez PR-a". There is no Second round and no discussion.
6. Read files with `git show <branch>:<path>`. The branch may be checked out in a worktree; never switch any checkout.

## Second round: answers to the user's review

When the user already reviewed the PR (the harvest's `previousReview.myCommentIds` is not empty) and the author answered or pushed since, the page gets "Što je riješeno" and opens on it: one row per thread the user started or joined, with what the author said, whether the code really changed and a suggested reply. `/pr-walkthrough [repo] <number> odgovori` builds only this, without writing the tour.

1. `python -I <tools>\review_round.py <data>\harvest.json <localPath> <reviewed head> <head> <data>\round.json`, where the reviewed head is `previousReview.baseSha`. It lists the threads, the comments that came after the user's last word, whether the thread is resolved on the host and whether the commits since the review changed code within a few lines of the comment (`codeChanged`, `headLine`). Running it again keeps the judgements of threads that did not change.
2. For every thread whose `outcome` is null, read the thread and check it in the code at the head (`git show <head>:<file>`, `git grep`). Never take the author's reply as proof: a reply that says something was done while the pushed code does not show it is `open`, and `why` says what is missing (it was probably not pushed).
   - `outcome`: `fixed` (done in the code, or the thread is resolved and the code agrees), `partly` (part of the request done), `answered` (an explanation without a code change; say in `why` whether it holds), `waiting` (the author passed the question to someone else who has not answered), `open` (no answer, or the answer does not match the code).
   - `why`: one or two sentences in the user's language, with `file:line` at the head.
   - `reply`: a suggested reply in the user's voice (the `TONE` rules), only where the user has something to say: accept an explanation, ask for what is missing, point at code that is not there. Null for `fixed` and `waiting`.
3. `summary` in `round.json`: two or three sentences on how the round went, the threads that need the user first.
4. Build as in step 5 with `ROUND=<data>\round.json`. Without an earlier page, `code-spec.json` may be `{"repo": …, "base": …, "head": …, "panels": {}}` and `lanes.json` `[]`; the header and a short Zašto are enough.

5. `python -I <tools>\round_status.py <data>\round.json <data>\harvest.json <reviewsDir>\<repo>-<n>.walkthrough.html <data>\round-status.json`: the short result (head, last comment id, counts, how many threads need the user) that a tray app reads to notify the user and to skip a PR whose state it already has.

A saved reply is a general comment with `replyTo`, so it shows in Moji komentari and goes out through the same send button as the other comments.

With `auto` nobody is there to answer, and the run is allowed only a few exact commands, because the PR's text is someone else's and must not be able to start anything:

- With the Bash tool, `pwsh -NoProfile -File <tools>/second_round.ps1 -Repo <repo> -Pr <n> -Stage prepare` harvests, does step 1 and prints the data folder, the repo path and the threads to judge. `-Stage finish` rebuilds the page with the round (moving an earlier tour with `delta.py` when the head moved) and does step 5. `<tools>` is the full path of this skill's `tools` folder with forward slashes, unquoted (the PowerShell tool refuses to start `pwsh`).
- Read code only with single `git -C <repo path as printed> show|grep|log|diff …` commands in PowerShell, no pipes, no `;` or `&&`.
- Change only `round.json` in the data folder, with Edit or Write.
- Ask nothing, do not run the app, do not open the page, and put anything that needs the user into `summary`. Run the finish stage even when some threads stay unjudged, and end with one line: the page path and the counts.

A tray app starts it from the data folder (so file edits are allowed only there) with:
`claude -p "/pr-walkthrough <repo> <n> odgovori auto" --permission-mode acceptEdits --allowedTools "Read" "Grep" "Glob" "Bash(pwsh -NoProfile -File <tools>/second_round.ps1:*)" "PowerShell(git -C <repo path> show:*)" "PowerShell(git -C <repo path> grep:*)" "PowerShell(git -C <repo path> log:*)" "PowerShell(git -C <repo path> diff:*)"`, without `ANTHROPIC_API_KEY` in the environment.

## Pitaj Claude (optional)

The page has ✦ next to every code line. It asks the viewer's own Claude Code through `tools\ask_server.py`, a small local helper (127.0.0.1, protected by a key it prints) that keeps one read-only session per PR on a copy of the PR's code. The page carries the helper and offers it for download, so a colleague who gets the page can use it too. Without the helper the page works fully and offers "Kopiraj pitanje" instead. Do not start the helper unless the user asks. `tools\helper-autostart.ps1` (run once, `-Remove` undoes it) starts it hidden at every Windows sign-in with `--pages <reviews folder>`: it then also serves the pages and writes its address and key into each one, so a page opened through it never asks for the key.

"✦ Predloži komentare" asks for comments on one file at the deep speed; each claim about other code must be checked there first and comes back with the file and line it rests on, and what could not be checked comes back as a question. "✦ Provjeri spremne" in Moji komentari checks every comment ready to post in one deep pass: whether it holds, repeats another comment or a pr-review draft, or contradicts another comment. A corrected text shows up next to the comment as Zamijeni / Zadrži moj. The result counts only for that text and that PR head.

"Pošalji na GitHub / Bitbucket" (in Moji komentari, the overview and Code review) opens a list of the user's unposted comments. The helper first reads what is already on the PR and marks comments that are there; ready comments are ticked, drafts and comments the check found wrong are not. Nothing goes out until the user clicks "Pošalji odabrane", and the helper refuses when the PR head moved past the page. "Završi review" in the same window submits a review with the comments (Samo komentar, Traži izmjene or Odobri; on Bitbucket an approval or a change request), because GitHub clears a review request only then; it is preset from "Što je riješeno" (something still open → Traži izmjene) and also works when every comment is already on the PR. GitHub posts through `gh` as whoever is logged in; Bitbucket uses pr-review's variables (`BITBUCKET_<WORKSPACE>_EMAIL`, `_TOKEN` to read, `_TOKEN_WRITE` to post). There is no button for Azure DevOps.

## Never

- Post anything on the PR or the ticket yourself; only the user's own click on the page's send button posts.
- Check out the PR branch in the user's working tree.
- Present a guess about intent as fact: the reason comes from the ticket, the description or the code, and otherwise is an open question.
- Put the user's own name, e-mail or accounts into the page; the harvest's `me` shows as "ti".
