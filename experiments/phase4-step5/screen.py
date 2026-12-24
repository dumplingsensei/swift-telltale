#!/usr/bin/env python3
"""Step 5 of Phase 4: screens public Swift packages by the rules in SCREENING.md, from GitHub's metadata alone.

    python3 experiments/phase4-step5/screen.py self-test
    python3 experiments/phase4-step5/screen.py run --work <folder>
    python3 experiments/phase4-step5/screen.py look --work <folder> <owner/name>
    python3 experiments/phase4-step5/screen.py facts --work <folder> <owner/name> ...

`run` asks GitHub for the pool, applies F1 to F8 and the order, and writes screening.json beside this file. What it was
told is kept in the work folder, and a run with the same folder asks only for what is missing; for a new answer, give a
new folder. `look` writes a package's manifests, workflows, README and contributing notes to the work folder for the
hand checks, and prints which modules its Sources/ import and under which `#if`. `facts` adds to screening.json what is
known of the finalists it is given, in that order. `self-test` uses made-up data and no network.

It needs `gh`, logged in, and only reads. Pull requests are handled in memory: the query asks for the merge time, the
time of the last change, the number of files and up to ten paths, never for a title, a body, an author or a number, and
only counts for each repository are printed or written. Of a workflow's run only its jobs' names, labels and times are
read out of the answer.
"""

import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEPT = HERE / "screening.json"

MIN_STARS, PUSHED = 300, "2026-10-01"
LICENCES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Zlib", "Unlicense"}
TOOLS_LIMIT = (6, 4)
C_FAMILY = (".c", ".cc", ".cpp", ".cxx", ".m", ".mm", ".h", ".hpp", ".s", ".S")
BYTES = (60_000, 1_000_000)
MAX_DEPENDENCIES, MIN_ELIGIBLE, FINALISTS = 3, 24, 6
WINDOW = ("2025-06-08T00:00:00Z", "2026-12-25T00:00:00Z")
LAST_SIX_MONTHS = "2026-06-25T00:00:00Z"
MAX_FILES = 10

EXCLUDED_ACCOUNTS = {"dumplingsensei", "joseph-cursio"}
# The repositories PLAN.md links are read from PLAN.md and added to these.
EXCLUDED = """
apple/swift-argument-parser apple/swift-collections swiftlang/swift-markdown apple/swift-algorithms
swiftlang/swift-build swiftlang/swift-package-manager swiftlang/swift-testing swiftlang/swift-syntax
swiftlang/swift-driver muter-mutation-testing/muter jwp23/swift-mutation-testing ericodx/swift-mutation-testing
joeoct-oss/Understudy swiftlang/swift-format onevcat/Rainbow dduan/Pathos johnsundell/plot
krzysztofzablocki/Difference jpsim/Yams pointfreeco/swift-snapshot-testing pointfreeco/swift-custom-dump
pointfreeco/swift-issue-reporting pointfreeco/xctest-dynamic-overlay mxcl/Version apple/swift-crypto apple/swift-asn1
swiftlang/swift-cmark realm/jazzy realm/SwiftLint fcanas/FFCParserCombinator Rightpoint/BonMot nalexn/ViewInspector
x-sheep/swift-property-based apple/swift-numerics apple/swift-async-algorithms TitouanVanBelle/XCTestHTMLReport
Carthage/Carthage johnno1962/injectionforxcode
""".split()

# A repository whose name is that of a product this repository does not name: the start of the name's SHA-256. It is
# judged like the others, and kept in screening.json as "name left out".
UNNAMED = {"7c0dadec1ca3214f"}


# GitHub

def gh(arguments, body=None):
    for attempt in range(5):
        done = subprocess.run(["gh", "api", *arguments], input=json.dumps(body) if body else None,
                              capture_output=True, text=True)
        if done.returncode == 0:
            return json.loads(done.stdout)
        if "HTTP 404" in done.stderr or "HTTP 409" in done.stderr:
            return None
        try:
            answer = json.loads(done.stdout)
            if body and answer.get("data") and all(e.get("type") == "NOT_FOUND" for e in answer.get("errors", [])):
                return answer
        except ValueError:
            pass
        time.sleep(5 * (attempt + 1))
    # The words of the error are left out: an answer about pull requests could be quoted in them.
    raise SystemExit("gh did not answer after 5 tries, with status %d" % done.returncode)


def graphql(query, **variables):
    return gh(["graphql", "--input", "-"], {"query": query, "variables": variables})["data"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cached(work, name, make):
    path = work / (name + ".json")
    if not path.exists():
        value = make()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=1) + "\n")
    return json.loads(path.read_text())


SEARCH = """query($q: String!, $after: String) { search(type: REPOSITORY, query: $q, first: 100, after: $after) {
  repositoryCount pageInfo { hasNextPage endCursor }
  nodes { ... on Repository { nameWithOwner stargazerCount isArchived isFork pushedAt licenseInfo { spdxId }
    primaryLanguage { name } squashMergeAllowed mergeCommitAllowed rebaseMergeAllowed
    defaultBranchRef { name target { oid } } } } } }"""


def pool():
    asked, queries, found = now(), [], {}
    ranges = [(MIN_STARS, None)]
    while ranges:
        low, high = ranges.pop()
        stars = "stars:%d..%d" % (low, high) if high else "stars:>=%d" % low
        query = "language:Swift is:public archived:false fork:false %s pushed:>=%s" % (stars, PUSHED)
        page = graphql(SEARCH, q=query)["search"]
        if page["repositoryCount"] > 1000:
            middle = (low + high) // 2 if high else low * 2
            ranges += [(middle + 1, high), (low, middle)]
            continue
        nodes = page["nodes"]
        while page["pageInfo"]["hasNextPage"]:
            page = graphql(SEARCH, q=query, after=page["pageInfo"]["endCursor"])["search"]
            nodes = nodes + page["nodes"]
        queries.append({"query": query, "count": page["repositoryCount"], "read": len(nodes)})
        for node in nodes:
            found[node["nameWithOwner"]] = node
    return {"asked": asked, "queries": queries, "repositories": list(found.values())}


def texts(repo, commit, paths):
    """The text of each path at the commit; None where GitHub gives none."""
    owner, name = repo.split("/")
    found = {}
    for start in range(0, len(paths), 40):
        part = paths[start:start + 40]
        fields = " ".join("f%d: object(expression: %s) { ... on Blob { text isTruncated } }"
                          % (i, json.dumps(commit + ":" + path)) for i, path in enumerate(part))
        answer = graphql("query($o: String!, $n: String!) { repository(owner: $o, name: $n) { %s } }" % fields,
                         o=owner, n=name)["repository"]
        for i, path in enumerate(part):
            blob = answer["f%d" % i]
            found[path] = blob["text"] if blob and not blob.get("isTruncated") else None
    return found


def tree(repo, commit):
    answer = gh(["repos/%s/git/trees/%s?recursive=1" % (repo, commit)])
    if answer is None:
        return {"truncated": True, "files": []}
    files = [[e["path"], e.get("size", 0)] for e in answer["tree"] if e["type"] == "blob" and e["mode"] != "120000"]
    return {"truncated": answer["truncated"], "files": files}


# The manifest

def bare(source, keep_strings):
    """The source without its comments, and without what its string literals say unless they are to be kept."""
    pattern = r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*[\s\S]*?\*/'

    def one(match):
        text = match.group(0)
        if text.startswith("/"):
            return " "
        return text if keep_strings else '""'
    return re.sub(pattern, one, source)


def calls(code, name):
    """What stands between the parentheses of each call of `.name(`, with where the call starts and ends."""
    found = []
    for match in re.finditer(r"\.%s\s*\(" % name, code):
        depth, at, quoted = 1, match.end(), False
        while at < len(code) and depth:
            c = code[at]
            if quoted and c == "\\":
                at += 1
            elif c == '"':
                quoted = not quoted
            elif not quoted:
                depth += (c == "(") - (c == ")")
            at += 1
        found.append((code[match.end():at - 1], match.start(), at))
    return found


def read_manifest(source):
    version = re.search(r"^\s*//\s*swift-tools-version\s*:?\s*((\d+)(?:\.(\d+))?[\w.-]*)", source,
                        re.IGNORECASE | re.MULTILINE)
    code = bare(source, False)
    plain = code
    for _, start, end in reversed(calls(code, "when")):
        plain = plain[:start] + plain[end:]
    named = sorted({p for p in re.findall(r"\.(\w+)\s*\(", plain) if p in
                    ("macOS", "iOS", "tvOS", "watchOS", "visionOS", "macCatalyst", "driverKit", "custom")})
    kinds = [k for k in ("systemLibrary", "binaryTarget", "macro") if calls(code, k)]
    if any("capability" in inside for inside, _, _ in calls(code, "plugin")):
        kinds.append("plugin")
    dependencies = set()
    for i, (inside, _, _) in enumerate(calls(bare(source, True), "package")):
        place = re.search(r'\b(url|path|id)\s*:\s*"([^"]*)"', inside)
        name = place.group(2).rstrip("/").split("/")[-1].lower() if place else "unread %d" % i
        dependencies.add(name[:-4] if name.endswith(".git") else name)
    dependencies.discard("swift-docc-plugin")
    kept = bare(source, True)
    tests = []
    for inside, _, _ in calls(kept, "testTarget"):
        name = re.search(r'\bname\s*:\s*"([^"]*)"', inside)
        tests.append(name.group(1) if name else "not a literal")
    return {"tools": [int(version.group(2)), int(version.group(3) or 0)] if version else None,
            "toolsAsWritten": version.group(1) if version else None,
            "givesPlatforms": bool(re.search(r"\bplatforms\b", plain)), "platforms": named,
            "targets": kinds, "dependencies": sorted(dependencies), "testTargets": tests,
            "readsEnvironment": bool(re.search(r"\benvironment\b|\bgetenv\b|\bContext\.", code))}


# The filters. Each gives None if the repository passes, or why it does not.

def f1(repo, excluded):
    account = repo.split("/")[0].lower()
    return "excluded" if repo.lower() in excluded or account in EXCLUDED_ACCOUNTS else None


def f2(licence):
    return None if licence in LICENCES else "licence %s" % licence


def f3(manifest):
    if manifest is None:
        return "no Package.swift"
    if manifest["tools"] is None:
        return "no tools version"
    if tuple(manifest["tools"]) > TOOLS_LIMIT:
        return "tools version above 6.4"
    if manifest["givesPlatforms"] and "macOS" not in manifest["platforms"]:
        return "platforms without macOS"
    return None


def sizes(files, folder):
    chosen = [size for path, size in files if path.startswith(folder) and path.endswith(".swift")]
    return {"files": len(chosen), "bytes": sum(chosen)}


def f4(manifest, listing):
    if listing["truncated"]:
        return None
    files = listing["files"]
    if not sizes(files, "Sources/")["files"]:
        return "no .swift file under Sources/"
    if not sizes(files, "Tests/")["files"]:
        return "no .swift file under Tests/"
    if any(path.startswith("Sources/") and path.endswith(C_FAMILY) for path, _ in files):
        return "C-family or assembler file under Sources/"
    return "target: " + ", ".join(manifest["targets"]) if manifest["targets"] else None


def f5(listing):
    if listing["truncated"]:
        return "truncated tree"
    for folder in ("Sources/", "Tests/"):
        size = sizes(listing["files"], folder)["bytes"]
        if not BYTES[0] <= size <= BYTES[1]:
            return "%s %s" % (folder, "too small" if size < BYTES[0] else "too large")
    return None


def f6(manifest):
    if "swift-syntax" in manifest["dependencies"]:
        return "depends on swift-syntax"
    return "more than 3 dependencies" if len(manifest["dependencies"]) > MAX_DEPENDENCIES else None


def runs_swift_test(text):
    return "swift test" in text or re.search(
        r"swiftlang/github-workflows/\.github/workflows/swift_package_test\.yml", text) is not None


# Pull requests

PULLS = """query($o: String!, $n: String!, $base: String!, $after: String) { repository(owner: $o, name: $n) {
  pullRequests(states: MERGED, baseRefName: $base, first: 50, after: $after,
               orderBy: {field: UPDATED_AT, direction: DESC}) {
    pageInfo { hasNextPage endCursor }
    nodes { mergedAt updatedAt changedFiles files(first: 10) { nodes { path } } } } } }"""


def in_window(pull):
    return WINDOW[0] <= pull["mergedAt"] < WINDOW[1]


def eligible(pull):
    if not in_window(pull) or not 1 <= pull["changedFiles"] <= MAX_FILES:
        return False
    paths = [node["path"] for node in (pull["files"] or {}).get("nodes") or []]
    return any(path.startswith("Sources/") and path.endswith(".swift") for path in paths)


def tally(pulls):
    chosen = [pull for pull in pulls if eligible(pull)]
    unread = [p for p in pulls if in_window(p) and 1 <= p["changedFiles"] <= MAX_FILES
              and len((p["files"] or {}).get("nodes") or []) != p["changedFiles"]]
    return {"merged": sum(map(in_window, pulls)), "eligible": len(chosen),
            "eligibleLastSixMonths": sum(pull["mergedAt"] >= LAST_SIX_MONTHS for pull in chosen),
            "filesNotAllGiven": len(unread)}


def count(repo, branch):
    owner, name = repo.split("/")
    asked, pulls, after = now(), [], None
    while True:
        page = graphql(PULLS, o=owner, n=name, base=branch, after=after)["repository"]["pullRequests"]
        pulls += page["nodes"]
        # A pull request is changed last when it is merged, or later: past this point none was merged in the window.
        if not page["pageInfo"]["hasNextPage"] or page["nodes"][-1]["updatedAt"] < WINDOW[0]:
            return {"asked": asked, **tally(pulls)}
        after = page["pageInfo"]["endCursor"]


def order(counts):
    """The repositories by eligible pull requests, most first, ties by name; and those whose account came before."""
    chosen, second, accounts = [], [], set()
    for repo in sorted(counts, key=lambda r: (-counts[r], r.lower())):
        account = repo.split("/")[0].lower()
        (second if account in accounts else chosen).append(repo)
        accounts.add(account)
    return chosen, second


# The commands

def excluded_names():
    plan = (HERE.parent.parent / "PLAN.md").read_text()
    linked = re.findall(r"https://github\.com/([\w.-]+/[\w.-]+)", plan)
    names = sorted({name.rstrip(".") for name in EXCLUDED + linked}, key=str.lower)
    found = {name.lower() for name in names}
    for name in names:
        owner, short = name.split("/")
        answer = graphql("query($o: String!, $n: String!) { repository(owner: $o, name: $n) { nameWithOwner } }",
                         o=owner, n=short)["repository"]
        if answer:
            found.add(answer["nameWithOwner"].lower())
    return sorted(found)


def slug(repo):
    return repo.replace("/", "__")


def digest(name):
    return hashlib.sha256(name.lower().encode()).hexdigest()[:16]


# The one name on the exclusion list that is not written out, for the same reason, by its own hash.
UNNAMED_EXCLUDED = {"a20aec34adacd972"}


def kept_name(repo):
    return "name left out" if digest(repo) in UNNAMED else repo


def run(work):
    asked = cached(work, "pool", pool)
    excluded = set(cached(work, "excluded", excluded_names))
    repositories = {r["nameWithOwner"]: r for r in asked["repositories"]}
    left = sorted(repositories, key=str.lower)
    funnel, judged = [{"filter": "pool", "left": len(left)}], {}

    def apply(name, why, record=False):
        nonlocal left
        reasons, passed = {}, []
        for repo in left:
            reason = why(repo)
            if record:
                judged.setdefault(repo, {})["droppedBy"] = name if reason else None
                if reason:
                    judged[repo]["reason"] = reason
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
            else:
                passed.append(repo)
        funnel.append({"filter": name, "of": len(left), "left": len(passed),
                       "reasons": dict(sorted(reasons.items(), key=lambda r: (-r[1], r[0])))})
        print("%s: %d of %d left" % (name, len(passed), len(left)), flush=True)
        left = passed

    def commit(repo):
        return repositories[repo]["defaultBranchRef"]["target"]["oid"]

    def manifest(repo):
        if not repositories[repo]["defaultBranchRef"]:
            return None
        text = cached(work, "manifest/" + slug(repo), lambda: texts(repo, commit(repo), ["Package.swift"]))
        return read_manifest(text["Package.swift"]) if text["Package.swift"] is not None else None

    def listing(repo):
        return cached(work, "tree/" + slug(repo), lambda: tree(repo, commit(repo)))

    def f7(repo):
        paths = [p for p, _ in listing(repo)["files"] if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p)]
        found = cached(work, "workflows/" + slug(repo), lambda: texts(repo, commit(repo), paths))
        judged[repo]["testWorkflows"] = sorted(p for p, text in found.items() if text and runs_swift_test(text))
        return None if judged[repo]["testWorkflows"] else "no workflow with swift test"

    def f8(repo):
        found = cached(work, "count/" + slug(repo),
                       lambda: count(repo, repositories[repo]["defaultBranchRef"]["name"]))
        judged[repo]["pullRequests"] = found
        return None if found["eligible"] >= MIN_ELIGIBLE else "fewer than 24 eligible"

    apply("F1", lambda r: f1(r, excluded))
    apply("F2", lambda r: f2((repositories[r]["licenseInfo"] or {}).get("spdxId")))
    apply("F3", lambda r: f3(manifest(r)))
    apply("F4", lambda r: f4(manifest(r), listing(r)))
    for repo in left:
        files = listing(repo)["files"]
        judged[repo] = {"sources": sizes(files, "Sources/"), "tests": sizes(files, "Tests/"),
                        "dependencies": manifest(repo)["dependencies"]}
    apply("F5", lambda r: f5(listing(r)), True)
    apply("F6", lambda r: f6(manifest(r)), True)
    apply("F7", f7, True)
    apply("F8", f8, True)
    chosen, second = order({repo: judged[repo]["pullRequests"]["eligible"] for repo in left})
    before = json.loads(KEPT.read_text()) if KEPT.exists() else {}
    KEPT.write_text(json.dumps({
        "asked": asked["asked"], "queries": asked["queries"], "window": WINDOW, "lastSixMonthsFrom": LAST_SIX_MONTHS,
        "exclusion": {
            "planAtCommit": "2426005eea1c86e87934f548d95c57b2de2a7332", "accounts": sorted(EXCLUDED_ACCOUNTS),
            "names": ["name left out: linked in PLAN.md" if digest(name) in UNNAMED_EXCLUDED else name
                      for name in sorted(excluded)],
            "droppedFromThePool": sorted((r for r in repositories if f1(r, excluded)), key=str.lower)},
        "funnel": funnel, "order": chosen, "leftOutForTheirAccount": second,
        "judged": {kept_name(repo): value for repo, value in judged.items()}, "finalists": before.get("finalists", {})}, indent=1) + "\n")
    print("in order: " + ", ".join("%s (%d)" % (r, judged[r]["pullRequests"]["eligible"]) for r in chosen))
    print("second of an account: " + (", ".join(second) or "none"))


def imports(source):
    """Each module the source imports, with the `#if` conditions it stands under."""
    found, stack = [], []
    for line in bare(source, False).split("\n"):
        text = line.strip()
        if text.startswith("#if"):
            stack.append(text)
        elif text.startswith(("#elseif", "#else")) and stack:
            stack[-1] = stack[-1].split(" / ")[0] + " / " + text
        elif text.startswith("#endif") and stack:
            stack.pop()
        else:
            match = re.match(r"(?:(?:@\w+(?:\([^)]*\))?|public|package|internal|private|fileprivate)\s+)*import\s+"
                             r"(?:(?:struct|class|enum|protocol|func|var|let|typealias)\s+)?(\w+)", text)
            if match:
                found.append((match.group(1), " > ".join(stack)))
    return found


def known(work, repo):
    metadata = next(r for r in json.loads((work / "pool.json").read_text())["repositories"]
                    if r["nameWithOwner"] == repo)
    return metadata, json.loads((work / "tree" / (slug(repo) + ".json")).read_text())["files"]


def look(work, repo):
    metadata, files = known(work, repo)
    commit = metadata["defaultBranchRef"]["target"]["oid"]
    papers = [p for p, _ in files if re.fullmatch(
        r"Package(@swift-[\d.]+)?\.swift|\.github/workflows/[^/]+\.ya?ml|(\.github/|docs/)?(README|CONTRIBUTING)[^/]*",
        p, re.IGNORECASE)]
    for path, text in texts(repo, commit, papers).items():
        place = work / "look" / slug(repo) / path
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(text or "")
        print(path)
    sources = [p for p, _ in files if p.startswith("Sources/") and p.endswith(".swift")]
    table, unread = {}, []
    for path, text in cached(work, "sources/" + slug(repo), lambda: texts(repo, commit, sources)).items():
        if text is None:
            unread.append(path)
        for module, under in imports(text or ""):
            table.setdefault((module, under), []).append(path)
    for (module, under), paths in sorted(table.items()):
        print("%s | %s | %d files, such as %s" % (module, under or "no condition", len(paths), paths[0]))
    print("%d files read, not read: %s" % (len(sources) - len(unread), unread or "none"))


def seconds(start, end):
    parse = datetime.datetime.fromisoformat
    return int((parse(end.replace("Z", "+00:00")) - parse(start.replace("Z", "+00:00"))).total_seconds())


def job_times(repo, branch, workflows):
    """The jobs, of a recent successful run on the default branch, of each workflow that runs the tests."""
    found = []
    for path in workflows:
        name = path.split("/")[-1]
        answer = gh(["repos/%s/actions/workflows/%s/runs?branch=%s&status=success&event=push&per_page=1"
                     % (repo, name, branch)])
        for one in (answer or {}).get("workflow_runs", []):
            jobs = gh(["repos/%s/actions/runs/%d/jobs?per_page=100" % (repo, one["id"])]) or {"jobs": []}
            for job in jobs["jobs"]:
                if job["conclusion"] == "success" and re.search(
                        "test", " ".join([job["name"], *(s["name"] for s in job["steps"])]), re.IGNORECASE):
                    steps = [{"name": s["name"], "seconds": seconds(s["started_at"], s["completed_at"])}
                             for s in job["steps"] if re.search(r"test", s["name"], re.IGNORECASE)
                             and s["conclusion"] == "success"]
                    found.append({"workflow": name, "day": one["created_at"][:10], "job": job["name"],
                                  "labels": job["labels"], "seconds": seconds(job["started_at"], job["completed_at"]),
                                  "testSteps": steps})
    return found


def facts(work, names):
    kept = json.loads(KEPT.read_text())
    kept["finalists"] = {}
    for repo in names:
        metadata, files = known(work, repo)
        commit = metadata["defaultBranchRef"]["target"]["oid"]
        manifest = read_manifest(json.loads((work / "manifest" / (slug(repo) + ".json")).read_text())["Package.swift"])
        tests = [p for p, _ in files if p.startswith("Tests/") and p.endswith(".swift")]
        found = cached(work, "tests/" + slug(repo), lambda: texts(repo, commit, tests))
        judged = kept["judged"][repo]
        kept["finalists"][repo] = {
            "stars": metadata["stargazerCount"], "licence": metadata["licenseInfo"]["spdxId"],
            "defaultBranch": metadata["defaultBranchRef"]["name"], "commit": commit, "lastPush": metadata["pushedAt"],
            "toolsVersion": manifest["toolsAsWritten"],
            "platforms": manifest["platforms"] if manifest["givesPlatforms"] else "not given",
            "otherManifests": [p for p, _ in files if re.fullmatch(r"Package@swift-[\d.]+\.swift", p)],
            "manifestReadsEnvironment": manifest["readsEnvironment"],
            "sources": judged["sources"], "tests": judged["tests"], "testTargets": manifest["testTargets"],
            "testFilesWithXCTestCase": sum("XCTestCase" in (t or "") for t in found.values()),
            "testFilesThatImportTesting": sum(any(m == "Testing" for m, _ in imports(t or "")) for t in found.values()),
            "testFilesNotRead": sum(t is None for t in found.values()),
            "dependencies": manifest["dependencies"], "pullRequests": judged["pullRequests"],
            "merges": {k: metadata[k] for k in ("squashMergeAllowed", "mergeCommitAllowed", "rebaseMergeAllowed")},
            "jobs": cached(work, "jobs/" + slug(repo), lambda: job_times(
                repo, metadata["defaultBranchRef"]["name"], judged["testWorkflows"]))}
        print(json.dumps({repo: kept["finalists"][repo]}, indent=1))
    KEPT.write_text(json.dumps(kept, indent=1) + "\n")


def self_test():
    def pull(merged="2026-01-01T00:00:00Z", files=1, paths=("Sources/A/a.swift",)):
        return {"mergedAt": merged, "changedFiles": files, "files": {"nodes": [{"path": p} for p in paths]}}

    checks = {
        "a plain one": eligible(pull()),
        "the window's first moment": eligible(pull(WINDOW[0])),
        "before the window": not eligible(pull("2025-06-07T23:59:59Z")),
        "the window's end is outside": not eligible(pull(WINDOW[1])),
        "ten files": eligible(pull(files=10)),
        "eleven files": not eligible(pull(files=11)),
        "no file": not eligible(pull(files=0, paths=())),
        "a test alone": not eligible(pull(paths=("Tests/A/a.swift",))),
        "another Sources folder": not eligible(pull(paths=("Example/Sources/a.swift", "Sources/A/a.md"))),
        "one of two": eligible(pull(files=2, paths=("README.md", "Sources/a.swift"))),
        "files not given": not eligible({**pull(), "files": None}),
        "the tally": tally([pull(), pull("2026-07-01T00:00:00Z"), pull(files=11), pull("2020-01-01T00:00:00Z"),
                            {**pull(), "files": None}])
        == {"merged": 4, "eligible": 2, "eligibleLastSixMonths": 1, "filesNotAllGiven": 1},
        "the order": order({"b/x": 30, "A/y": 30, "a/z": 40, "c/w": 99, "d/v": 24, "C/u": 25})
        == (["c/w", "a/z", "b/x", "d/v"], ["A/y", "C/u"]),
    }
    manifest = read_manifest('''// swift-tools-version: 5.9
import PackageDescription
// .package(url: "https://example.com/not/this", from: "1.0.0") .macro(name: "no")
let package = Package(name: "A", platforms: [.iOS(.v13), .macOS(.v11)], /* .binaryTarget( */
  dependencies: [.package(url: "https://example.com/a/One.git", from: "1.0.0"), .package(path: "../Two"),
    .package(name: "One", url: "https://example.com/a/one", from: "2.0.0"),
    .package(url: "https://example.com/apple/swift-docc-plugin", from: "1.0.0")],
  targets: [.target(name: "A", dependencies: [.product(name: "X", package: "One")],
      plugins: [.plugin(name: "P", package: "One")]),
    .testTarget(name: "ATests", dependencies: ["A"])])
''')
    small = read_manifest('// swift-tools-version:6.1\nlet p = Package(name: "A", targets: [.target(name: "A", '
                          'swiftSettings: [.define("X", .when(platforms: [.linux]))]), .plugin(name: "Q", '
                          'capability: .buildTool()), .macro(name: "M"), .binaryTarget(name: "B", path: "b")])')
    phone = read_manifest('//swift-tools-version:5\nlet p = Package(name: "A", platforms: [.iOS(.v13)], targets: '
                          '[.target(name: "A", linkerSettings: [.linkedFramework("X", .when(platforms: [.macOS]))])])')
    listing = {"truncated": False, "files": [["Sources/A/a.swift", 60_000], ["Tests/A/b.swift", 1_000_000],
                                             ["Examples/x.h", 5]]}
    checks.update({
        "the manifest": manifest == {
            "tools": [5, 9], "toolsAsWritten": "5.9", "givesPlatforms": True, "platforms": ["iOS", "macOS"], "targets": [],
            "dependencies": ["one", "two"], "testTargets": ["ATests"], "readsEnvironment": False},
        "the manifest passes F3 and F6": f3(manifest) is None and f6(manifest) is None,
        "a condition is no platform": not small["givesPlatforms"] and f3(small) is None,
        "targets that are not plain": small["targets"] == ["binaryTarget", "macro", "plugin"],
        "iOS alone": phone["tools"] == [5, 0] and f3(phone) == "platforms without macOS",
        "no manifest": f3(None) == "no Package.swift",
        "no tools version": f3(read_manifest("import PackageDescription")) == "no tools version",
        "a comment before the tools version, and a platform's version from a constant": f3(read_manifest(
            '// A licence\n// swift-tools-version:6.0.1\nlet v = "14"\nlet p = Package(name: "A", platforms: '
            '[.macOS(v)])')) is None,
        "tools version 6.5": f3({**manifest, "tools": [6, 5]}) == "tools version above 6.4",
        "tools version 6.4": f3({**manifest, "tools": [6, 4]}) is None,
        "swift-syntax": f6({**manifest, "dependencies": ["swift-syntax"]}) == "depends on swift-syntax",
        "four dependencies": f6({**manifest, "dependencies": list("abcd")}) is not None,
        "the files": f4(manifest, listing) is None and f5(listing) is None,
        "a header": f4(manifest, {**listing, "files": listing["files"] + [["Sources/A/a.h", 1]]}) is not None,
        "a byte too many": f5({**listing, "files": listing["files"] + [["Tests/c.swift", 1]]}) == "Tests/ too large",
        "a truncated tree": f5({"truncated": True, "files": []}) == "truncated tree",
        "the exclusion": f1("Apple/Swift-X", {"apple/swift-x"}) and f1("Dumplingsensei/a", set()) and not f1("a/b", set()),
        "the licence": f2("MIT") is None and f2("NOASSERTION") and f2(None),
        "the workflow": runs_swift_test("run: swift test") and not runs_swift_test("run: swift build")
        and runs_swift_test("uses: swiftlang/github-workflows/.github/workflows/swift_package_test.yml@main"),
        "the imports": imports("import A\n#if canImport(UIKit)\n@_exported import UIKit\n#else\nimport B\n#endif\n// import C")
        == [("A", ""), ("UIKit", "#if canImport(UIKit)"), ("B", "#if canImport(UIKit) / #else")],
    })
    failed = [name for name, held in checks.items() if not held]
    print("%d of %d hold" % (len(checks) - len(failed), len(checks)) + "".join("\nfails: " + name for name in failed))
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("self-test", "run", "look", "facts"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--work", type=Path)
    given = parser.parse_args()
    if given.command == "self-test":
        return self_test()
    if not given.work:
        parser.error("--work is needed")
    if given.command == "run":
        run(given.work)
    elif given.command == "look":
        for name in given.names:
            look(given.work, name)
    else:
        facts(given.work, given.names)
    return 0


if __name__ == "__main__":
    sys.exit(main())
