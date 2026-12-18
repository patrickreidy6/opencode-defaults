"""Read-only leads from one local Git commit. Python 3.10+, no packages."""
import argparse
import ast
from collections import defaultdict
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote

SOURCE = set("""
.py .js .jsx .ts .tsx .mjs .cjs .go .rs .java .cs .kt .rb .swift .c .h .cpp .hpp
.php .scala .lua .vue .svelte .sh .bash .ps1 .cmd .sql .yaml .yml .toml .service
.timer .md .mdx .rst .adoc .tf .gradle .bat .r .jl .dart .ex .exs .fs .clj
""".split())
SKIP = set("""
vendor node_modules dist build target generated archive archives .venv .cache
third_party third-party coverage fixtures snapshots __snapshots__ secrets private
""".split())
LINK = re.compile(r"(?<!\\)\]\(<?([^()\s<>]+)>?(?:\s+\"[^\"]*\")?\)")
COMMAND = re.compile(r"(?:^|\s)(?:\./)?((?:scripts|bin|tools)/[\w./-]+)(?=\s|$)")
TEST = re.compile(r"(^|[./_-])(tests?|specs?)([./_-]|$)", re.I)


def git(root, *args, data=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", "-C", str(root), "--no-replace-objects", *args],
        input=data, capture_output=True, check=True, timeout=60, env=env
    ).stdout


def blobs(root, commit, paths, stats):
    rows = git(root, "ls-tree", "--full-tree", "-rlzt", commit)
    selected = []
    total = 0
    for row in rows.split(b"\0")[:-1]:
        meta, raw = row.split(b"\t", 1)
        mode, _, oid, size = meta.split()
        path = raw.decode("utf-8", "surrogateescape")
        paths.add(path)
        low = path.lower()
        if not mode.startswith(b"100") or set(low.split("/")) & SKIP:
            continue
        if low.endswith((".min.js", ".generated.ts", ".pb.go", ".lock.yaml")):
            continue
        if posixpath.splitext(low)[1] not in SOURCE and posixpath.basename(low) not in {
            "dockerfile", "makefile", "justfile", "jenkinsfile"
        }:
            continue
        if int(size) > 512 * 1024 or total + int(size) > 32 * 1024**2 or len(selected) >= 8000:
            stats["over_limit"] += 1
            continue
        selected.append((path, oid))
        total += int(size)
    stream = io.BytesIO(git(root, "cat-file", "--batch",
                            data=b"".join(oid + b"\n" for _, oid in selected)))
    for path, oid in selected:
        header = stream.readline().split()
        if header[:2] != [oid, b"blob"]:
            raise ValueError("missing object")
        raw = stream.read(int(header[2]))
        if stream.read(1) != b"\n":
            raise ValueError("incomplete blob")
        if b"\0" in raw:
            stats["binary"] += 1
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            stats["encoding"] += 1
            continue
        yield path, oid, text


def references(path, text, paths, leads, headings, fragments):
    markdown = path.lower().endswith((".md", ".mdx"))
    workflow = path.startswith(".github/workflows/") or path.endswith((".timer", ".service")) \
        or posixpath.basename(path) in {"Makefile", "Justfile", ".gitlab-ci.yml"}
    if not (markdown or workflow):
        return
    if markdown:
        headings[path] = set()
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        if markdown:
            marker = re.match(r"^\s*(`{3,}|~{3,})", line)
            if marker:
                if fence is None:
                    fence = marker[1]
                elif marker[1].startswith(fence):
                    fence = None
                continue
            if fence:
                continue
            # Approximate GitHub section links. Confirm against the actual renderer.
            heading = re.match(r"^#{1,6}\s+(.+)", line)
            if heading:
                slug = re.sub(r"[^\w -]", "", heading[1].strip().lower()).replace(" ", "-")
                base, index = slug, 0
                while slug in headings[path]:
                    index += 1
                    slug = f"{base}-{index}"
                headings[path].add(slug)
            headings[path].update(re.findall(r'<a\s+(?:id|name)="([^"]+)"', line))
            line = re.sub(r"`[^`]*`", "", line)
        elif line.lstrip().startswith("#"):
            continue
        for target in (LINK if markdown else COMMAND).findall(line):
            target, _, anchor = target.partition("#")
            target = unquote(target.split("?")[0])
            if not target or re.match(r"[/\\]|[\w+.-]+:", target) or any(c in target for c in "$}{…"):
                continue
            base = posixpath.dirname(path) if markdown else ""
            dest = posixpath.normpath(posixpath.join(base, target))
            if markdown and anchor and path.lower() in {"readme.md", "agents.md", "claude.md"}:
                fragments.append((f"{path}:{n}", dest, unquote(anchor)))
            if dest not in paths and dest != "." and not dest.startswith("../") and dest != "..":
                leads["link" if markdown else "command"].append([f"{path}:{n}", dest])


def scan(root):
    commit = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    paths, stats = set(), defaultdict(int)
    groups, leads = defaultdict(list), defaultdict(list)
    headings, fragments = {}, []
    for path, oid, text in blobs(root, commit, paths, stats):
        stats["read"] += 1
        count = text.count("\n") + int(bool(text) and not text.endswith("\n"))
        if count >= 10:
            groups["file", oid].append((count, path))
        references(path, text, paths, leads, headings, fragments)
        if path.endswith(".py"):
            try:
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    lines = node.end_lineno - node.lineno + 1
                    test = node.name.startswith("test")
                    if lines < (3 if test else 8):
                        continue
                    where = f"{path}:{node.lineno}"
                    if test:
                        node.name = "test"
                    digest = sha256(ast.dump(node).encode()).digest()
                    groups["test" if test else "function", digest].append((lines, where))
            except (SyntaxError, RecursionError, ValueError):
                stats["unparsed_python"] += 1
        if count > 300:
            if path.lower().endswith((".md", ".mdx", ".adoc", ".rst")):
                leads["large_doc"].append([count, path])
            elif TEST.search(path):
                leads["large_test"].append([count, path])
    for source, dest, anchor in fragments:
        if dest in headings and anchor not in headings[dest]:
            leads["section"].append([source, f"{dest}#{anchor}"])
    for (kind, _), matches in groups.items():
        if len(matches) > 1:
            leads[kind].append([matches[0][0], *[loc for _, loc in matches]])
    for key, items in leads.items():
        if key not in ("link", "command", "section"):
            items.sort(key=lambda item: -item[0])
        elif key == "link":
            items.sort(key=lambda item: ("/references/" in item[0], "/" in item[0]))
    return dict(commit=commit, stats=dict(stats), counts={k: len(v) for k, v in leads.items()},
                sample=dict(leads))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path.cwd())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inventory", action="store_true",
                      help="List immediate checkout directories only, ignoring gitfiles and links")
    mode.add_argument("--summary", action="store_true", help="Show counts without the location lists")
    mode.add_argument("--category", help="Show all locations for one category listed in the summary")
    args = parser.parse_args()
    root = args.path.resolve(strict=True)
    if args.inventory:
        result = sorted(p.name for p in root.iterdir()
                        if p.resolve() == p and (p / ".git").is_dir()
                        and (p / ".git").resolve() == p / ".git")
    else:
        result = scan(root)
        if args.summary:
            del result["sample"]
        elif args.category is not None:
            groups = result["sample"]
            if args.category not in groups:
                parser.error("Choose a category present in --summary")
            result["sample"] = {args.category: groups[args.category]}
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Scan incomplete ({type(error).__name__}). Check local Git, HEAD and object availability.")
