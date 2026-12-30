"""Derive work-specific prerequisites from project facts, documents and tasks."""
from __future__ import annotations

import re

import delivery
import mockups

PROFILE = ("new existing enhancement", "cli api web mobile desktop", "stateless database external",
           "public authenticated roles", "single multi", "standalone integrated",
           "ordinary sensitive", "local hosted enterprise", "solo team")

# Each role maps to its producer and substantive headings. One file can satisfy multiple roles.
RULES = {
    "discovery": ("shape-idea", "Problem", "Audience", "Assumptions"),
    "prd": ("write-prd", "Problem", "Goals", "Non-goals", "Success", "Scope", "Journeys"),
    "requirements": ("write-requirements", "Functional requirements", "Testable scenarios"),
    "process": ("map-process", "Purpose", "Handoffs"),
    "design-system": ("write-design-system", "Visual direction", "Semantic design tokens"),
    "ui-spec": ("write-ui-spec", "Views", "Verification"),
    "prototype": ("create-mockup", "Prototype"),
    "architecture": ("write-architecture", "Context", "Proposed shape"),
    "data-model": ("write-data-model", "Core entities", "State machines"),
    "migration": ("plan-data-migration", "Slices", "Compatibility"),
    "contract": ("write-integration-contract", "Parties", "Fields", "Errors"),
    "decision": ("record-decision", "Decision", "Consequences"),
    "threat-model": ("security-pass", "STRIDE threat matrix"),
    "nfr": ("write-nfr", "Targets"),
    "design": ("write-design", "Requirement coverage", "Approach", "Failure", "Testing"),
    "test-strategy": ("write-test-strategy", "Risks and layers", "Commands"),
    "test-plan": ("write-test-plan", "Cases", "Entry & exit criteria"),
    "release-notes": ("ship-notes", "Release notes"),
    "rollback": ("plan-rollback", "Spoken sentence", "Steps"),
    "runbook": ("write-runbook", "Diagnose", "Mitigate"),
    "monitoring": ("spec-observability", "Signals"),
    "post-release": ("project-memory", "Post-release review"),
}
RELEASE = {"release-notes", "rollback", "runbook", "monitoring"}
WEIGHTS = {"completeness": 20, "correctness": 20, "testability": 15, "traceability": 15,
           "consistency": 10, "edge_cases": 10, "clarity": 10}
PLACEHOLDER = re.compile(r"\b(?:TBD|TODO|FIXME)\b|\(unknown\)|<[^<>\n]{2,100}>")


def score(ratings):
    """Human ratings, 0–4 per dimension. A score never grants approval."""
    if not isinstance(ratings, dict) or set(ratings) != set(WEIGHTS) or any(
            type(v) is not int or not 0 <= v <= 4 for v in ratings.values()):
        raise ValueError("Rate every dimension 0–4: " + ", ".join(WEIGHTS))
    total = sum(ratings[k] * w for k, w in WEIGHTS.items()) / 4
    return {"score": total, "recommendation": "review" if total >= 90 else "minor improvements" if total >= 80
            else "revise" if total >= 65 else "rework"}


def section(text, name):
    match = re.search(r"^#{1,5} +(?:\d+(?:\.\d+)*\.? +)?" + re.escape(name) + r"\b.*?$", text, re.M | re.I)
    if not match:
        return ""
    depth = len(match[0]) - len(match[0].lstrip("#"))
    return re.split(r"^#{1," + str(depth) + r"}\s+", text[match.end():], maxsplit=1, flags=re.M)[0].strip()


def substantive(text):
    lines = re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines()
    return any(len(re.findall(r"\w+", PLACEHOLDER.sub("", line))) >= 3
               for line in lines if not line.startswith(("#", "~~~", "| ---")))


def quality(role, doc):
    body = re.sub(r"<!--.*?-->", "", doc.get("authored", doc["body"]), flags=re.S)
    issues = ["Complete " + key for key in RULES[role][1:] if not substantive(section(body, key))]
    if role in {"prd", "requirements"} and doc["meta"].get("type") not in (
            {"prd"} if role == "prd" else {"requirements", "feature-spec"}):
        issues.append("Use a typed document so the trace validator can read the IDs")
    if role == "prd":
        scenarios = set(re.findall(r"(?m)^\|\s*(TS-[\w-]+)\s*\|", body))
        criteria = re.findall(r"(?m)^\|\s*(AC-[\w-]+)\s*\|([^|]*)\|([^|]*)\|", body)
        if not re.search(r"\bG-[\w-]*\d\b", body) or not criteria or any(
                not substantive(s) or not scenarios.intersection(re.findall(r"TS-[\w-]+", refs))
                for _, s, refs in criteria):
            issues.append("Provide goals and observable AC rows linked to declared TS scenarios")
    if role == "requirements":
        rows = [[v.strip(" *\x60") for v in line.strip("|").split("|")]
                for line in body.splitlines() if re.match(r"^\|\s*\x60?R-[\w-]+\x60?\s*\|", line)]
        must = [r for r in rows if len(r) >= 3 and r[2].lower() == "must"]
        if not must or any(len(r) < 5 or not substantive(r[1]) or not r[4] or
                           not re.search(r"\bAC-[\w-]+", r[3]) or PLACEHOLDER.search(" ".join(r[:5])) for r in must):
            issues.append("Supply Must statements with AC traces and expected outcomes")
        for token in ("Given", "When", "Then"):
            if not re.search(r"(?im)^\s*" + token + r"\s+\w", body):
                issues.append("Missing scenario step " + token)
    if role == "design-system":
        for name in ("--bg-canvas", "--text-primary", "--accent-primary", "--on-accent"):
            row = re.search(r"(?m)^\| *`?" + name + r"`? *\|[^|]*\|([^|]+)\|", body)
            if not row or not row[1].strip() or PLACEHOLDER.search(row[1]):
                issues.append("Supply light token " + name)
        if not re.search(r"(?im)^- +\*\*Brand / aesthetic mood:\*\* +[^<\s]", body):
            issues.append("Record the chosen visual direction")
    if role == "ui-spec":
        inventory = re.findall(r"(?m)^\| *(V-[\w-]+) *\|(.+)$", body)
        if not inventory:
            issues.append("Declare the screen inventory")
        for key, cells in inventory:
            fields = [v.strip() for v in cells.strip().rstrip("|").split("|")]
            view = section(body, key)
            if (len(fields) < 5 or not all(v and not PLACEHOLDER.search(v) for v in fields[:5])
                    or not substantive(view) or PLACEHOLDER.search(view)):
                issues.append("Complete screen and behavior for " + key)
        for label in ("entry", "happy", "loading", "empty", "error", "permission", "keyboard", "responsive",
                      "success", "return", "navigation", "unsaved", "long content"):
            if label not in body.lower():
                issues.append("Missing UI behavior: " + label)
    if role == "test-plan":
        cases = [line.strip("|").split("|") for line in section(body, "Cases").splitlines()
                 if re.match(r"^\|\s*TC-[\w-]+\s*\|", line)]
        if not cases or any(len(r) < 6 or not re.search(r"\b(?:SC|R)-[\w-]+", r[2])
                            or not r[5].strip() or PLACEHOLDER.search(r[5]) for r in cases):
            issues.append("Link TC cases to requirements or scenarios and specify expected results")
    return issues


def applicability(profile, tier, needs):
    required = set(needs)
    if tier in ("M", "L"):
        required.update(("discovery", "prd", "requirements", "architecture", "design", "nfr",
                         "test-strategy", "test-plan", "release-notes", "rollback"))
    if tier == "L" or profile & {"hosted", "enterprise"}:
        required.update(("rollback", "monitoring", "runbook", "release-notes"))
    if profile & {"web", "mobile", "desktop"}:
        required.update(("design-system", "ui-spec"))
    if profile & {"database", "external"}:
        required.add("data-model")
    if profile & {"api", "integrated", "external"}:
        required.add("contract")
    if profile & {"roles", "authenticated", "sensitive", "multi", "integrated"}:
        required.add("threat-model")
    return required


def roles_for(doc):
    meta = doc["meta"]
    declared = meta.get("x-sdlc-artifacts")
    if isinstance(declared, list):
        return {s for s in declared if isinstance(s, str)}
    kind = meta.get("type")
    aliases = {"feature-spec": "requirements", "discover": "discovery"}
    return {aliases.get(kind, kind)} if isinstance(kind, str) else set()


def linked_traces(body, declared, docs, homes, work):
    """Only follow explicitly selected cases, never assign all scenarios of a shared requirement."""
    ids = re.compile(r"\b(?:R|SC|TC)-[\w-]+")
    refs = set(ids.findall(body)).intersection(homes)
    for case in (refs | declared):
        if not case.startswith("TC-"):
            continue
        for path in homes.get(case, []):
            doc = docs[path]
            if doc["meta"].get("type") != "qa" or doc["meta"].get("x-sdlc-work") not in (None, work):
                continue
            for line in doc["body"].splitlines():
                cells = line.strip().strip("|").split("|")
                if len(cells) >= 3 and cells[0].strip() == case:
                    refs.update(set(ids.findall(cells[2])).intersection(homes))
    return refs


def plan(root, bundle):
    docs, tier = bundle["docs"], bundle["tier"]
    tasks = {k: t for k, t in bundle["tasks"].items() if t["status"] != "withdrawn"}
    dod = docs.get("context/definition-of-done.md")
    meta = dod["meta"] if dod else {}
    raw = meta.get("x-sdlc-profile", [])
    profile = {x for x in raw if isinstance(x, str)} if isinstance(raw, list) else set()
    managed = tier in ("M", "L") or bool(profile) or bool(raw)
    installed = (root / ".agents/ai-sdlc").is_dir() or (root / ".agents/ai-sdlc-install.json").is_file()
    problems = []
    if installed or managed or (tasks and (root / "context").is_dir() and not dod):
        if not tier:
            problems.append("Set delivery tier in context/definition-of-done.md")
        planning = not tasks and "new" in profile
        if not dod or (not planning and (meta.get("status") != "stable" or not meta.get("verified")
                                         or "(unknown)" in dod["body"])):
            problems.append("Certify the definition of done")
        agents = root / "AGENTS.md"
        if not planning and (not agents.is_file() or agents.is_symlink() or not re.search(
                r"(?im)^\s*-\s*\*\*Test:\*\* +(?!.*\(unknown\))\S", agents.read_text(encoding="utf-8"))):
            problems.append("Record the verified Test command")
    if managed:
        if profile.difference(" ".join(PROFILE).split()):
            problems.append("Unrecognized profile value")
        for choices in PROFILE:
            if len(profile.intersection(choices.split())) != 1:
                problems.append("Choose one: " + choices)
    exceptions = {}
    declarations = meta.get("x-sdlc-exceptions", [])
    if not isinstance(declarations, list):
        problems.append("Supply x-sdlc-exceptions as a list")
        declarations = []
    for row in declarations:
        if (not isinstance(row, dict) or not isinstance(row.get("role"), str) or row["role"] not in RULES
                or row.get("state") not in ("deferred", "not applicable") or
                not all(isinstance(row.get(field), str) and row[field].strip()
                        for field in ("reason", "by", "evidence", "revisit"))):
            problems.append("Document exception role, state, reason, owner, evidence and revisit point")
        else:
            exceptions[row["role"]] = row
    active = {p: d for p, d in docs.items() if d["meta"].get("status") not in {"withdrawn", "deprecated", "archived"}}
    scopes = {t["work"] or "" for t in tasks.values()}
    if not scopes:
        scopes = {d["meta"].get("x-sdlc-work") for d in active.values()
                  if roles_for(d).intersection(RULES) and isinstance(d["meta"].get("x-sdlc-work"), str)} or {""}
    rows = []
    stale = {x["doc"] for x in bundle["stale_sources"]} | {x["path"] for x in bundle["stale_docs"]}
    for work in sorted(scopes):
        scoped = {tid: t for tid, t in tasks.items() if (t["work"] or "") == work}

        def add(role, state, reason, skill, phase="build", paths=None, ids=None):
            rows.append({"work": work, "role": role, "state": state, "reason": reason,
                         "skill": skill, "phase": phase, "paths": paths or [], "tasks": sorted(scoped if ids is None else ids)})
        if problems:
            add("context", "incomplete", ". ".join(problems), "setup-context")
        if not managed:
            continue
        applicable = {p: d for p, d in active.items() if d["meta"].get("x-sdlc-work") in (work, "*") or
                      (len(scopes) == 1 and not d["meta"].get("x-sdlc-work"))}
        needs = set()
        for doc in applicable.values():
            declared = doc["meta"].get("x-sdlc-artifacts")
            if declared is not None and (not isinstance(declared, list) or
                    any(not isinstance(v, str) or v not in RULES for v in declared)):
                add("context", "incomplete", "Correct x-sdlc-artifacts in " + doc["path"], "setup-context")
            value = doc["meta"].get("x-sdlc-needs", [])
            if not isinstance(value, list) or not all(isinstance(v, str) and v in RULES for v in value):
                add("context", "incomplete", "Invalid x-sdlc-needs", "setup-context")
            else:
                needs.update(value)
        for task in scoped.values():
            files = task["files_to_touch"]
            if any(re.search(r"\.(?:tsx|jsx|vue|svelte|html)$", f) for f in files):
                needs.update(("design-system", "ui-spec"))
            if any(re.search(r"(^|/)migrations?/|\.sql$", f) for f in files):
                needs.update(("migration", "data-model"))
        required = applicability(profile, tier, needs)
        for role, (skill, *_) in RULES.items():
            phase = "release" if role in RELEASE else "follow-up" if role == "post-release" else "build"
            matches = [p for p, d in applicable.items() if role in roles_for(d)]
            if role == "post-release" and tier == "L" and not matches:
                add(role, "pending", "Review outcomes after deployment", skill, phase)
                continue
            if role not in required and not matches:
                exc = exceptions.get(role)
                if exc:
                    add(role, exc["state"], f"{exc['reason']} ({exc['by']}, {exc['evidence']}). Revisit {exc['revisit']}",
                        skill, "follow-up")
                else:
                    add(role, "not applicable", "Outside selected profile and declared needs", skill, phase)
                continue
            if not matches:
                add(role, "missing", "Create or link " + role, skill, phase)
                continue
            for path in matches:
                doc = docs[path]
                issues = quality(role, doc)
                progress = None
                if role == "prototype":
                    views = doc["meta"].get("x-sdlc-views")
                    expected = set(views) if isinstance(views, list) and all(isinstance(v, str) for v in views) else set()
                    progress, error, skill = mockups.inspect_suite(root, doc, work, expected)
                    if error:
                        issues.append(error)
                    elif issues:
                        skill = "create-mockup"
                    if progress.get("scope") == "full":
                        inventory = {v for d in applicable.values() if "ui-spec" in roles_for(d)
                                     for v in re.findall(r"(?m)^\| *(V-[\w-]+) *\|", d["body"])}
                        if inventory - expected:
                            issues.append("Full scope missing " + ", ".join(sorted(inventory - expected)))
                            skill = "create-mockup"
                if path in stale:
                    state, reason = "stale", "Refresh changed sources"
                elif issues:
                    state, reason = "incomplete", ". ".join(issues)
                elif not delivery.approved(doc):
                    state = "stale" if doc["meta"].get("status") == "stable" else "review"
                    reason = "Review contents and obtain current owner approval"
                else:
                    state, reason = "current", "Approved content"
                add(role, state, reason, skill, phase, [path])
                if progress:
                    rows[-1]["mockup"] = progress
        known = {key for key, paths in bundle["trace_homes"].items() if set(paths).intersection(applicable)}
        for tid, t in scoped.items():
            if t["status"] in {"outline", "draft", "blocked"}:
                continue
            body = bundle["task_sections"].get(tid, {}).get("body", docs[t["path"]]["body"])
            gaps = []
            if not work:
                gaps.append("work ID")
            traces = {ref.rsplit("#", 1)[-1].rsplit(".", 1)[-1] for ref in t["covers"]}
            if not traces or (tier in ("M", "L") and not traces.issubset(known)):
                gaps.append("declared requirement or test references")
            if tier in ("M", "L") and t["kind"] == "dev":
                missing = linked_traces(body, traces, docs, bundle["trace_homes"], work) - traces
                if missing:
                    gaps.append("task links for " + ", ".join(sorted(missing)))
            if not t["files_to_touch"]:
                gaps.append("files or components")
            if not re.search(r"(?im)^(?:#+\s+.*(?:done criteria|acceptance)|.*\*\*Acceptance)", body):
                gaps.append("acceptance criteria")
            if not re.search(r"(?im)(?:^#+ [^\n]*(?:verification|verify)|\*\*(?:verify|prove):\*\*)", body):
                gaps.append("verification command")
            cases = set(re.findall(r"\bTC-[\w-]+", body))
            local = set(re.findall(r"(?m)^\|\s*(TC-[\w-]+)\s*\|", body))
            local.update(re.findall(r"(?m)^\s*-\s+\x60?(TC-[\w-]+)\x60?\s+.*Given .*When .*Then ", body))
            if not cases or not cases.issubset(known | local):
                gaps.append("declared test cases")
            if gaps:
                add(tid, "incomplete", "Supply " + ", ".join(gaps), "write-dev-tasks", paths=[t["path"]], ids=[tid])
        if tier in ("M", "L"):
            active_must = {key for key, paths in bundle["must_homes"].items() if paths.intersection(applicable)}
            planned = {ref.rsplit("#", 1)[-1].rsplit(".", 1)[-1] for t in scoped.values() for ref in t["covers"]}
            if scoped and active_must - planned:
                add("planning", "incomplete", "Link tasks to " + ", ".join(sorted(active_must - planned)),
                    "write-dev-tasks")
            if any(x["enforced"] and x["doc"] in applicable for x in bundle["category_gaps"]):
                add("coverage", "incomplete", "Fix missing or unresolved coverage categories", "write-test-plan")
            uncovered = bundle["prd_acceptance"]["enforced_uncovered"]
            if any(item.startswith(info["label"] + ".") for path, info in bundle["prd_acceptance"]["by_prd"].items()
                   if path in applicable for item in uncovered):
                add("acceptance", "incomplete", "Trace all applicable PRD acceptance criteria", "write-requirements")
        if tier == "L":
            for phase in sorted({t["phase"] for t in scoped.values() if t.get("phase")}):
                if not any(t["kind"] == "gate" and t.get("phase") == phase for t in scoped.values()):
                    add("gate", "missing", "Add a gate task for " + phase, "write-dev-tasks")
            if scoped and not any(t["kind"] in {"qa", "gate"} for t in scoped.values()):
                add("qa", "missing", "Add a QA task for this feature", "write-dev-tasks")
    missing = sorted({r["skill"] for r in rows if installed and r["state"] in {"missing", "incomplete"}
                      and not (root / ".agents/skills" / r["skill"] / "SKILL.md").is_file()})
    return {"tier": tier, "profile": sorted(profile), "managed": managed, "rows": rows,
            "missing_skills": missing, "weights": WEIGHTS}


def blockers(report, release=False, ids=None):
    return [r for r in report["rows"] if r["state"] not in {"current", "not applicable"}
            and (r["phase"] == "build" or (release and r["phase"] == "release"))
            and (ids is None or set(ids).intersection(r["tasks"]))]
