"""Delivery gates shared by the work graph, closeout and the offline dashboard."""
from __future__ import annotations

import datetime
import re
import json
import subprocess
import time
import sys
from contextlib import contextmanager
from pathlib import Path

import memory

UPSTREAM = {"prd", "requirements", "feature-spec", "architecture", "design", "design-system",
            "data-model", "contract", "nfr", "decision"}

HEADER_ATTESTATION_RE = re.compile(
    r"^\s*-\s*\*\*(?:Status|Source revision / approval evidence|Approval evidence(?:\s*/\s*revision)?):\*\*[^\n]*$",
    re.I,
)

# Mark records bookkeeping, including historical imports. Release always requires separate verification.
TRANSITIONS = {
    "outline": {"draft", "ready"},
    "draft": {"outline", "ready"},
    "ready": {"draft", "in_progress", "in_review", "done"},
    "in_progress": {"in_review", "done", "ready"},
    "in_review": {"changes_requested", "done"},
    "changes_requested": {"in_progress", "in_review"},
    "blocked": {"draft", "ready"},
    "done": set(),
    "withdrawn": set(),
}


def pending_decisions(task, bundle):
    scopes = {task["work"], "task:" + task["id"]}
    return [d for d in task["blocked_by_decisions"]
            if d in bundle["open_decisions"] or d not in bundle["resolved_decisions"]
            or (d in bundle["decision_scopes"] and not scopes.intersection(bundle["decision_scopes"][d]))]


def unresolved(task, bundle):
    """One policy for new work, re-entry, packets, claims and forward transitions."""
    tid = task["id"]
    reasons = []
    if bundle["errors"] and tid not in bundle["qa_repairs"]:
        reasons.append("validation errors")
    if bundle["severe_ids"]:
        reasons.append("open S1/S2 bugs")
    if bundle["decision_conflicts"]:
        reasons.append("conflicting decisions " + ", ".join(bundle["decision_conflicts"]))
    if bundle["blocked_by"].get(tid) or bundle["blocked_by"].get(task["work"]):
        reasons.append("open blockers")
    if any(bundle["tasks"].get(dep, {}).get("status") != "done" for dep in task["depends_on"]):
        reasons.append("unfinished dependencies")
    pending = pending_decisions(task, bundle)
    if pending:
        reasons.append("pending decisions " + ", ".join(pending))
    if tid in bundle["approval_gaps"]:
        reasons.append("approval required for " + ", ".join(bundle["approval_gaps"][tid]))
    if tid in bundle["artifact_blocks"]:
        reasons.append("artifact prerequisites " + ", ".join(bundle["artifact_blocks"][tid]))
    return reasons


def check_reservation(task, claims, owner):
    for tid, claim in claims.items():
        if task["id"] == tid:
            if owner != claim["owner"]:
                raise ValueError(f"{tid} is reserved by {claim['owner']}. Provide the matching --owner.")
        elif (claim.get("track") == task["track"] or not claim.get("files") or not task["files_to_touch"]
              or set(claim["files"]).intersection(task["files_to_touch"])):
            raise ValueError(f"conflicting reservation for {tid}")


def check_transition(task, status, bundle):
    old = task["status"]
    # An evidence-only repair must still be possible on a legacy completed task.
    if old == status == "done":
        if bundle["memory_errors"]:
            raise ValueError("Repair project memory before editing evidence")
        return
    if status in {"ready", "in_progress", "in_review", "done"}:
        reasons = unresolved(task, bundle)
        if reasons:
            raise ValueError(f"unresolved prerequisites for {task['id']}: " + ", ".join(reasons))
    if old == status:
        return
    allowed = TRANSITIONS.get(old, set())
    if old not in {"done", "withdrawn"}:
        allowed = allowed | {"withdrawn", "blocked"}
    if status not in allowed:
        raise ValueError(f"invalid transition {old} -> {status} for {task['id']}")


def authored(body):
    """Ignore generator-owned tables and legacy header status/approval mirrors, keeping authored prose."""
    for kind, title in (("coverage", "traceability"), ("index", "PRD and feature index")):
        pattern = (rf"(?m)(?:^## Generated {title} \(do not edit manually\)\n\n)?"
                   rf"^<!-- ai-sdlc:{kind}:start -->\n((?:[^\n]*\n)*?)^<!-- ai-sdlc:{kind}:end -->$")
        def generated(match):
            lines = match[1].splitlines()
            if all(not x or x.startswith(("|", "- **Active items:", "- **Must uncovered:", "- **JUnit:"))
                   for x in lines):
                return ""
            return match[0]
        if f"<!-- ai-sdlc:{kind}:start -->" in body:
            body = re.sub(pattern, generated, body)
    # Strip legacy top-of-body Status / Approval evidence metadata bullets above the first `## ` heading
    # so marking a document stable/approved never self-invalidates its approval digest.
    lines = body.splitlines()
    out = []
    in_header = True
    for line in lines:
        if in_header and line.startswith("## "):
            in_header = False
        if in_header and HEADER_ATTESTATION_RE.match(line):
            continue
        out.append(line)
    return "\n".join(out).rstrip()


def approval_digest(doc):
    """Exclude attestation and status so a signer can review a draft before promotion."""
    meta = {k: v for k, v in doc["meta"].items() if k not in {"verified", "status"}}
    payload = {"path": doc["path"], "meta": meta, "body": authored(doc["body"])}
    if "prototype_digest" in doc:
        payload["prototype"] = doc["prototype_digest"]
    return "sha256:" + memory.digest(payload)


def approved(doc):
    meta = doc["meta"]
    if meta.get("status") != "stable":
        return False
    for row in meta.get("verified") or []:
        if not isinstance(row, dict) or row.get("revision") != approval_digest(doc):
            continue
        if not all(isinstance(row.get(k), str) and row[k].strip().lower() not in {"", "unknown", "tbd", "(unknown)"}
                   for k in ("by", "at", "evidence")):
            continue
        try:
            datetime.date.fromisoformat(row["at"][:10])
        except ValueError:
            continue
        return True
    return False


def approval_gaps(docs, tasks, stale, homes, sources):
    upstream = {p: doc for p, doc in docs.items() if doc["meta"].get("type") in UPSTREAM}
    invalid = {p for p, d in upstream.items() if not approved(d)} | stale
    work_docs = {}
    for path, doc in upstream.items():
        work = doc["meta"].get("x-sdlc-work")
        if isinstance(work, str) and work and doc["meta"].get("status") not in {"withdrawn", "archived", "deprecated"}:
            work_docs.setdefault(work, set()).add(path)
    result = {}
    for tid, task in tasks.items():
        pending = [task["path"], *work_docs.get(str(task["work"]), ()), *work_docs.get("*", ()),
                   *(ref.split("#", 1)[0] for ref in task["read_first"] if isinstance(ref, str))]
        for trace in task["covers"]:
            short = trace.rsplit("#", 1)[-1].rsplit(".", 1)[-1]
            pending.extend(homes.get(trace, homes.get(short, [])))
        seen = set()
        while pending:
            path = pending.pop()
            if not isinstance(path, str) or path in seen or path not in docs:
                continue
            seen.add(path)
            for src in docs[path]["meta"].get("sources") or []:
                pending.append(src.get("path") if isinstance(src, dict) else src)
        sources[tid] = sorted(seen - {task["path"]})
        gaps = sorted(seen & invalid)
        if gaps:
            result[tid] = gaps
    return result


def verification(root: Path, bundle: dict):
    """A positive verdict attests a particular suite and set of tasks at one exact checkout."""
    tasks = {tid: t for tid, t in bundle["tasks"].items() if t["status"] == "done"}
    out = {"verified": False, "verified_tasks": [], "missing": sorted(tasks), "reason": "No completed tasks"}
    if not tasks:
        return out
    try:
        state = memory.snapshot(root)
        records = memory.read_records(root)
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError):
        return {**out, "reason": "Cannot validate Git snapshot or project memory"}
    if not state["head"] or not state["fingerprint"]:
        return {**out, "reason": "Candidate revision or contents unavailable"}
    config = bundle["docs"].get("context/definition-of-done.md", {}).get("meta", {})
    required = config.get("x-sdlc-required-checks", ["test:repo"])
    if not isinstance(required, list) or not required or not all(isinstance(c, str) and c.startswith("test:") for c in required):
        return {**out, "reason": "Invalid x-sdlc-required-checks in definition-of-done.md"}
    current = []
    out["required_checks"] = required
    for rec in records:
        snap = rec["snapshot"]
        if snap.get("head") == state["head"] and rec["basis"].get("snapshot") == state["fingerprint"]:
            current.append(rec)
        elif (rec["data"].get("kind") == "test-run" and not rec["basis"].get("snapshot")
              and snap.get("head") == state["head"]):
            # A command that failed to start or changed the checkout is unverified.
            current.append(rec)
    current.sort(key=lambda r: r["at"])
    for tid, task in tasks.items():
        verdict = None
        tests = {}
        for rec in current:
            data = rec["data"]
            if task["work"] and data.get("work") != task["work"]:
                continue
            if (data.get("task") and data["task"] != tid) or ("tasks" in data and tid not in data["tasks"]):
                continue
            if data.get("kind") == "review":
                if data.get("verdict") in {"blocked", "not_ready", "changes_requested"}:
                    verdict = None
                elif (data.get("verdict") == "ready" and data.get("source")
                      and (data.get("task") == tid or tid in data.get("tasks", []))):
                    verdict = rec
            elif data.get("kind") == "test-run":
                tests[(data["work"], data["case"])] = rec
        if not verdict:
            continue
        data = verdict["data"]
        if data["source"].startswith("file:"):
            actual = memory.file_state(root, data["source"][5:])
            if not actual or not actual.startswith(("f:", "x:")) or actual != verdict.get("source_state"):
                continue
        cases = set(required) | set(data.get("checks", []))
        # An observed negative result cannot be hidden by omitting a case from a later report.
        cases.update(case for work, case in tests if work == data["work"])
        passed = 0
        mapped = set()
        for case in cases:
            test = tests.get((data["work"], case))
            if test and test["at"] >= verdict["at"]:
                break
            if test and test["data"].get("exit_code") == 0 and memory.evidence(test, state) == "pass":
                passed += 1
                observed = test["data"]
                source = observed.get("mapping_source", "")
                if source.startswith("file:") and (not test.get("source_state") or
                        test["source_state"] != memory.file_state(root, source[5:])):
                    source = ""
                for link in observed.get("links", []):
                    target = link.get("to", "")
                    if source or observed.get("junit", {}).get(target.split("#")[-1]) == "passed":
                        mapped.add(target)
            elif not any(not state["dirty"] and w["case"] == case and w["expires"] >= datetime.date.today().isoformat()
                         and w["revision"] == state["head"] for w in data.get("waivers", [])):
                break
        else:
            if passed:
                expected = bundle.get("proof_targets", {}).get(tid, [])
                missing = sorted(set(expected) - mapped)
                if missing:
                    out.setdefault("missing_proof", {})[tid] = missing
                    continue
                out.setdefault("mapped", {})[tid] = sorted(mapped)
                out["verified_tasks"].append(tid)
    out["missing"] = sorted(set(tasks) - set(out["verified_tasks"]))
    out["verified"] = not out["missing"]
    out["reason"] = ("Current checks and Ready evidence" if out["verified"] else
                     "Missing, stale or unsuccessful checks or Ready verdict for " + ", ".join(out["missing"][:6]))
    if out.get("missing_proof"):
        out["reason"] = "Missing mapped evidence: " + ", ".join(sorted(
            {target for targets in out["missing_proof"].values() for target in targets})[:8])
    out["head"] = state["head"]
    out["dirty"] = state["dirty"]
    return out


@contextmanager
def claims_lock(path: Path):
    """Serialize read/validate/replace across worktrees. Never steal an uncertain lock."""
    lock = path.with_suffix(".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + 5
    while True:
        try:
            lock.mkdir()
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ValueError(f"claims lock busy: {lock}. Confirm no active writer before removing a stale lock.")
            time.sleep(0.04)
    try:
        yield
    finally:
        lock.rmdir()


def release_closeout(root, head):
    """A release prompt also requires successful governance checks on the same candidate."""
    script = Path(__file__).resolve().parents[2] / "pack-doctor/scripts/doctor.py"
    try:
        ready = subprocess.run([sys.executable, str(script), "readiness", "--scope", "release", "--compact"],
                               cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=15)
        context = json.loads(ready.stdout)
        if ready.returncode or not isinstance(context, dict) or context.get("status") != "configured":
            return False
        proc = subprocess.run([sys.executable, str(script), "closeout", "--strict", "--compact"],
                              cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=90)
        report = json.loads(proc.stdout)
        if not isinstance(report, dict):
            return False
        verification = report.get("verification") or {}
        return (proc.returncode == 0 and report.get("status") == "clean" and report.get("items") == []
                and verification.get("verified") is True and verification.get("head") == head
                and verification.get("dirty") is False)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
