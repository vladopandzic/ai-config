"""Checks every claim in a pr-review manifest against git and the local NuGet cache; exit 1 when a claim is wrong."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FILE_EXTENSIONS = "cs|xaml|csproj|props|targets|json|config|toml|yml|yaml|ps1|py|ts|tsx|js|sql|md|xml|resx|sln"
FILE_REF = re.compile(r"(?<![\w/])([\w.\-/]+\.(?:" + FILE_EXTENSIONS + r"))(?::(\d+)(?:-(\d+))?)?\b")
LINE_REF = re.compile(r"\b(?:red|redu|reda|redovi|redove|redova|linija|liniji|linije|linijama|liniju)\s+(\d+(?:\s*(?:,|i|-|–|/)\s*\d+)*)", re.IGNORECASE)
BACKTICK = re.compile(r"`([^`\n]+)`")
QUOTED = re.compile(r"[\"„“”]([^\"„“”\n]{12,}?)[\"“”]")
STRING_LITERAL = re.compile(r'"([^"\n]+)"')
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
CODE_FENCE = re.compile(r"```.*?```", re.DOTALL)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[\"`(A-ZČĆŠŽĐ])")
HEDGES = ["čini mi se", "vjerojatno", "mislim da", "pretpostavljam", "koliko vidim", "ako se ne varam", "nisam siguran",
          "nisam provjerio", "moguće da"]
BASE_MARKERS = ["prije", "na starom", "na bazi", "stari pin", "dosad", "do sad", "više ne", "nekad", "uklonjen", "maknut"]
SUGGESTION_MARKERS = ["?", "preimenova", "predlažem", "npr.", "umjesto", "nazvati", "bi li", "jel ok", "ima li smisla"]
CSHARP_WORDS = {"throw", "new", "null", "return", "true", "false", "await", "async", "void", "var", "this", "base", "string",
                "int", "bool", "class", "public", "private", "static", "readonly", "using", "else", "default", "catch",
                "finally", "when", "nameof", "typeof", "Task", "None", "operation"}
COMMENT_HEADER = re.compile(r"^##\s+PR-COMMENT\s+(\d+)\s*\|\s*(inline|general|reply)\s*\|\s*(.+?)\s*\|\s*(\S+)\s*\|\s*posted=(\S+)\s*$")


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    return result.stdout if result.returncode == 0 else None


class Tree:
    def __init__(self, repo, sha, prefix):
        self.repo, self.sha, self.prefix = repo, sha, prefix
        listing = git(repo, "ls-tree", "-r", "--name-only", sha) or ""
        self.paths = [prefix + path for path in listing.splitlines()]
        self._lines = {}

    def label(self):
        return f"{self.prefix or ''}@{self.sha[:8]}"

    def lines(self, path):
        if path not in self._lines:
            text = git(self.repo, "-c", "core.quotepath=off", "show", f"{self.sha}:{path[len(self.prefix):]}")
            self._lines[path] = None if text is None else text.lstrip("﻿").splitlines()
        return self._lines[path]

    def has_word(self, word):
        return subprocess.run(["git", "-C", str(self.repo), "grep", "-q", "-w", "-F", "-e", word, self.sha],
                              capture_output=True).returncode == 0

    def has_text(self, text):
        return subprocess.run(["git", "-C", str(self.repo), "grep", "-q", "-F", "-e", text, self.sha],
                              capture_output=True).returncode == 0


def trees_at(repo, sha):
    trees = [Tree(repo, sha, "")]
    for line in (git(repo, "ls-tree", "-r", sha) or "").splitlines():
        meta, path = line.split("\t", 1)
        mode, kind, pin = meta.split()
        submodule_dir = Path(repo) / path
        if kind == "commit" and (submodule_dir / ".git").exists() and git(submodule_dir, "cat-file", "-e", pin) is not None:
            trees.append(Tree(submodule_dir, pin, path + "/"))
    return trees


class Packages:
    def __init__(self, trees):
        self.root = Path(os.environ.get("NUGET_PACKAGES") or Path.home() / ".nuget" / "packages")
        self.references, self._blobs = set(), None
        pattern = re.compile(r'<Package(?:Reference|Version)\s+Include="([^"]+)"\s+Version="([^"]+)"')
        for tree in trees:
            for path in tree.paths:
                if path.endswith((".csproj", ".props")):
                    self.references.update(pattern.findall("\n".join(tree.lines(path) or [])))

    def blobs(self):
        if self._blobs is None:
            self._blobs = []
            for package_id, version in sorted(self.references):
                folder = self.root / package_id.lower() / version
                for file in folder.glob("lib/**/*"):
                    if file.suffix in (".xml", ".dll"):
                        self._blobs.append((f"{package_id} {version}", file.read_bytes()))
        return self._blobs

    def find(self, word):
        needle = word.encode()
        return next((name for name, blob in self.blobs() if needle in blob), None)


class Checker:
    def __init__(self, args):
        self.repo = args.repo
        self.head_trees = trees_at(args.repo, args.head)
        self.base_trees = trees_at(args.repo, args.base)
        self.packages = Packages(self.head_trees)
        self.head, self.base = args.head, args.base
        self.findings = {}
        if args.findings:
            for finding in json.loads(Path(args.findings).read_text(encoding="utf-8-sig"))["findings"]:
                if finding.get("manifest"):
                    self.findings[int(finding["manifest"])] = finding
        self.comments = {}
        if args.harvest:
            for comment in json.loads(Path(args.harvest).read_text(encoding="utf-8-sig")).get("comments", []):
                self.comments[str(comment["id"])] = comment.get("text") or ""
        self.problems = self.questions = 0

    def report(self, mark, text):
        if mark == "❌":
            self.problems += 1
        elif mark == "?":
            self.questions += 1
        print(f"  {mark} {text}")

    def resolve_file(self, name, trees, preferred=None):
        name = name.replace("\\", "/")
        matches = [(tree, path) for tree in trees for path in tree.paths
                   if path == name or path.endswith("/" + name)]
        if len(matches) > 1 and preferred:
            shared = [len(os.path.commonprefix([path, preferred])) for _, path in matches]
            closest = [match for match, length in zip(matches, shared) if length == max(shared)]
            matches = closest if len(closest) == 1 else matches
        return matches

    def is_file_stem(self, word):
        return any(Path(path).stem == word for tree in self.head_trees for path in tree.paths)

    def type_file(self, identifier):
        return self.resolve_file(identifier + ".cs", self.head_trees)

    def show_line(self, tree, path, number):
        lines = tree.lines(path) or []
        if not 1 <= number <= len(lines):
            return None
        return lines[number - 1].strip()[:110]

    def check_anchor(self, kind, path, line, body):
        if kind == "inline":
            head_tree = self.head_trees[0]
            if path not in head_tree.paths:
                self.report("❌", f"sidro: {path} ne postoji na headu")
                return
            diff = git(self.repo, "diff", self.base, self.head, "--", path) or ""
            added, context, new_line = set(), set(), 0
            for diff_line in diff.splitlines():
                hunk = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", diff_line)
                if hunk:
                    new_line = int(hunk.group(1))
                elif diff_line.startswith(("+++", "---")):
                    continue
                elif diff_line.startswith("+"):
                    added.add(new_line)
                    new_line += 1
                elif diff_line.startswith(" "):
                    context.add(new_line)
                    new_line += 1
            number = int(line)
            state = "dodana" if number in added else "kontekst" if number in context else None
            text = self.show_line(head_tree, path, number)
            if state is None:
                self.report("❌", f"sidro: linija {number} nije u diffu | {text}")
            else:
                self.report("✅", f"sidro: linija {number} u diffu ({state}) | {text}")
        elif kind == "reply" and self.comments and path not in self.comments:
            self.report("❌", f"odgovor na komentar {path} koji nije u harvestu")

    def check_file_refs(self, sentence, inline_path):
        for name, start, end in FILE_REF.findall(sentence):
            if ".." in name:
                continue
            trees = self.head_trees
            matches = self.resolve_file(name, trees, inline_path)
            if not matches:
                trees = self.base_trees
                matches = self.resolve_file(name, trees)
                if not matches:
                    self.report("❌", f"{name}: nema ga ni na headu ni na bazi")
                    continue
            if len(matches) > 1:
                self.report("?", f"{name}: više fajlova ({', '.join(path for _, path in matches[:4])})")
                continue
            tree, path = matches[0]
            where = "" if trees is self.head_trees else " (samo na bazi)"
            if not start:
                self.report("✅" if not where else "?", f"{path} postoji{where}")
                continue
            for number in sorted({int(start), int(end or start)}):
                text = self.show_line(tree, path, number)
                if text is None:
                    self.report("❌", f"{path}:{number} izvan fajla {tree.label()}")
                else:
                    self.report("?", f"{path}:{number} {tree.label()}{where} | {text}")

    def check_line_refs(self, sentence, inline_path):
        for match in LINE_REF.finditer(sentence):
            before = sentence[:match.start()]
            candidates = [(ref.start(), self.resolve_file(ref.group(1), self.head_trees, inline_path))
                          for ref in FILE_REF.finditer(before)]
            candidates += [(ref.start(), self.type_file(ref.group(1).strip())) for ref in BACKTICK.finditer(before)]
            candidates = [(position, found[0]) for position, found in candidates if len(found) == 1]
            target, explicit = (max(candidates, key=lambda candidate: candidate[0])[1], True) if candidates else (None, False)
            last_position = max((position for position, _ in candidates), default=0)
            if inline_path and (target is None or "ovdje" in before[last_position:].lower()):
                target, explicit = (self.head_trees[0], inline_path), False
            numbers = [int(number) for number in re.findall(r"\d+", match.group(1))]
            if target is None:
                self.report("?", f"'{match.group(0)}': ne znam na koji se fajl odnosi (napiši Fajl.cs:N)")
                continue
            tree, path = target
            guess = "" if explicit else " (pretpostavljen fajl komentara; napiši Fajl.cs:N)"
            for number in numbers:
                text = self.show_line(tree, path, number)
                if text is None:
                    mark, detail = ("❌" if explicit else "?"), "izvan fajla"
                else:
                    mark, detail = "?", text
                self.report(mark, f"'{match.group(0)}' → {path}:{number} {tree.label()}{guess} | {detail}")

    def find_identifier(self, word):
        for tree in self.head_trees:
            if tree.has_word(word):
                return "head", tree.label()
        package = self.packages.find(word)
        if package:
            return "paket", package
        for tree in self.base_trees:
            if tree.has_word(word):
                return "baza", tree.label()
        return None, None

    def check_identifiers(self, sentence, code_blocks):
        about_base = any(marker in sentence.lower() for marker in BASE_MARKERS)
        suggestion = any(marker in sentence.lower() for marker in SUGGESTION_MARKERS)
        for span in BACKTICK.findall(sentence):
            for literal in STRING_LITERAL.findall(span):
                self.check_literal(f'"{literal}"')
            words = {word for word in IDENTIFIER.findall(STRING_LITERAL.sub("", span))
                     if len(word) >= 4 and word not in CSHARP_WORDS and (re.search(r"[A-Z_]", word))}
            for word in sorted(words):
                if re.search(r"\b" + re.escape(word) + r"\b", code_blocks) or self.is_file_stem(word):
                    continue
                where, label = self.find_identifier(word)
                if where == "baza" and not about_base:
                    self.report("❌" if not suggestion else "?", f"`{word}` postoji samo na bazi ({label}), a rečenica ne govori o prije")
                elif where is None:
                    self.report("?" if suggestion else "❌", f"`{word}` nema ni na headu, ni u paketima, ni na bazi"
                                + (" (prijedlog novog imena?)" if suggestion else ""))

    def check_literal(self, text, finding=None):
        if any(tree.has_text(text) for tree in self.head_trees):
            return
        proof = json.dumps((finding or {}).get("proof", {}), ensure_ascii=False)
        text = text.strip('"').rstrip("… .")
        if text in proof:
            self.report("✅", f"{text[:80]}: iz dokaza nalaza")
        elif any(text in comment for comment in self.comments.values()):
            self.report("✅", f"{text[:80]}: iz postojećeg komentara")
        elif any(tree.has_text(text) for tree in self.base_trees):
            self.report("?", f"{text[:80]}: postoji samo na bazi")
        else:
            self.report("?", f"{text[:80]}: nije u kodu, dokazu ni komentarima")

    def check_certainty(self, prose, finding):
        certainty = (finding or {}).get("certainty")
        if certainty is None:
            self.report("?", "nalaz nema oznaku sigurno/pitanje")
            return
        if certainty == "sigurno":
            for hedge in HEDGES:
                if hedge in prose.lower():
                    self.report("❌", f"sigurno, a nacrt ima ogradu \"{hedge}\": makni je ili je to pitanje")
        elif "?" not in prose:
            self.report("❌", "pitanje bez ijednog upitnika")

    def check_comment(self, number, kind, path, line, body):
        finding = self.findings.get(number)
        certainty = (finding or {}).get("certainty", "?")
        location = f"{path}:{line}" if kind == "inline" else ("odgovor na " + path if kind == "reply" else "općenit")
        print(f"#{number} {kind} {location} [{certainty}]" + (f" {finding['id']}" if finding else ""))
        self.check_anchor(kind, path, line, body)
        code_blocks = "\n".join(CODE_FENCE.findall(body))
        if code_blocks:
            proof_status = (finding or {}).get("proof", {}).get("status")
            mark = "✅" if proof_status in ("red-test", "mutant", "repro", "measured") else "?"
            self.report(mark, f"kod u komentaru ({len(CODE_FENCE.findall(body))} blok), dokaz nalaza: {proof_status}")
        prose = CODE_FENCE.sub(" ", body)
        inline_path = path if kind == "inline" else None
        for sentence in SENTENCE_END.split(prose):
            self.check_file_refs(sentence, inline_path)
            self.check_line_refs(sentence, inline_path)
            self.check_identifiers(sentence, code_blocks)
            for quoted in QUOTED.findall(BACKTICK.sub("", sentence)):
                self.check_literal(quoted, finding)
        self.check_certainty(prose, finding)


def read_manifest(path):
    comments, current = [], None
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        header = COMMENT_HEADER.match(line)
        if header:
            current = [int(header.group(1)), header.group(2), header.group(3), header.group(4), []]
            comments.append(current)
        elif current:
            current[4].append(line)
    return [(number, kind, path, line, "\n".join(body).strip()) for number, kind, path, line, body in comments]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--findings")
    parser.add_argument("--harvest")
    parser.add_argument("--only", help="comma separated comment numbers")
    args = parser.parse_args()
    only = {int(number) for number in args.only.split(",")} if args.only else None
    checker = Checker(args)
    for number, kind, path, line, body in read_manifest(args.manifest):
        if only is None or number in only:
            checker.check_comment(number, kind, path, line, body)
    print(f"\n❌ {checker.problems} · ? {checker.questions} (svaki ? pročitaj i potvrdi, ili makni rečenicu)")
    sys.exit(1 if checker.problems else 0)


if __name__ == "__main__":
    main()
