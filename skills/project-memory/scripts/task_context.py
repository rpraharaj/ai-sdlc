"""Select active, attributable task guidance and budget serialized handoffs."""
from __future__ import annotations

from collections import Counter
import re

import delivery
import memory

INACTIVE = {"archived", "deprecated", "withdrawn"}


def excluded(bundle):
    return ({path for path, doc in bundle["docs"].items() if doc["meta"].get("status") in INACTIVE}
            | {x["doc"] for x in bundle["stale_sources"]} | {x["path"] for x in bundle["stale_docs"]})


def health(bundle, pinned):
    tasks = {k: t for k, t in bundle["tasks"].items() if t["status"] != "withdrawn"}
    inactive = excluded(bundle)
    missing = {}
    for tid, task in tasks.items():
        pending = delivery.pending_decisions(task, bundle)
        if pending or tid in bundle["artifact_blocks"] or tid in bundle["approval_gaps"]:
            missing[tid] = sorted(set(pending + bundle["artifact_blocks"].get(tid, [])
                                      + bundle["approval_gaps"].get(tid, [])))
    return {"missing_context": missing, "inactive_pins": sorted(inactive.intersection(pinned)),
            "stale_sources": len(bundle["stale_sources"]) + len(bundle["stale_docs"]),
            "decision_conflicts": sorted(bundle["decision_conflicts"]),
            "stale_decisions": bundle["stale_decisions"], "memory_errors": bundle["memory_errors"],
            "unlinked_tasks": sorted(tid for tid, t in tasks.items() if not t["covers"])}


def upstream(bundle, task):
    tid = task["id"]
    docs = bundle["docs"]
    ids = set(task["blocked_by_decisions"])
    homes = [bundle["decision_homes"][d] for d in sorted(ids) if d in bundle["decision_homes"]]
    for ref in task["covers"]:
        key = ref.rsplit("#", 1)[-1].rsplit(".", 1)[-1]
        ids.update((ref, key))
        homes.extend(bundle["trace_homes"].get(key, []))
    homes.extend(bundle["task_sources"][tid])
    ui = {}
    for row in bundle["artifact_plan"]["rows"]:
        if tid not in row["tasks"] or row["state"] != "current" or row["phase"] != "build":
            continue
        homes.extend(row["paths"])
        if row["role"] in {"design-system", "ui-spec", "prototype"}:
            ui.setdefault(row["role"], []).extend(row["paths"])
            if row.get("mockup"):
                folder = row["mockup"]["path"]
                ui[folder] = {"manifest": folder + "/manifest.json", "review": folder + "/reviews/review.json",
                              "views": docs[row["paths"][0]]["meta"]["x-sdlc-views"],
                              "revision": docs[row["paths"][0]]["prototype_digest"]}
    items = []
    inactive = excluded(bundle)
    match = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, sorted(ids))) + r")(?![\w-]|\.\w)") if ids else None
    for path in dict.fromkeys(homes):
        if path in inactive or path not in docs or path == task["path"]:
            continue
        doc = docs[path]
        meta = doc["meta"]
        lines = [line.strip() for line in doc["body"].splitlines() if match and match.search(line)]
        items.append({"path": path, "title": meta.get("title", path), "status": meta.get("status", "draft"),
                      "revision": delivery.approval_digest(doc), "matched_lines": lines[:15],
                      "more_matches": max(0, len(lines) - 15)})
    return items, ui


def guidance(root, bundle, task):
    records = bundle["memory_records"]
    if not records:
        return None, []
    tid, work = task["id"], task["work"]
    files = set(task["files_to_touch"])
    state = memory.snapshot(root)
    resolved = memory.resolution_sets(records)
    closed = memory.closed_decision_ids(records)
    handles = memory.handle_map(records)
    retired = memory.compacted_ids(records)
    result = {"active_decisions": [], "task_records": [], "open_issues": [], "stale_evidence": [],
              "project_counts": {"explicit_blockers": len(bundle["blocked_by"]),
                                 "severe_bugs": len(bundle["severe_ids"])}}
    lessons = set()
    ordered = sorted(records, key=lambda r: (r["at"], r["id"]), reverse=True)
    for rec in ordered:
        rid, item = rec["id"], rec["data"]
        direct = memory.matches_task_filter(item, tid)
        if not (direct or (work and item["work"] == work and not item.get("task")) or files.intersection(rec["paths"])):
            continue
        if rid in retired:
            continue
        entry = memory.record_entry(rec, state, *resolved, closed, handles)
        if entry["state"] in memory.CLOSED_DECISION_STATES | {"resolved", "retired"}:
            continue
        if entry["state"] in {"stale", "unverified"} or memory.source_status(root, rec) in {"changed", "missing"}:
            result["stale_evidence"].append(rid)
            continue
        short = {key: entry[key] for key in ("id", "handle", "kind", "state", "topic", "summary", "reason",
                                              "source", "status", "severity", "next_step", "at") if key in entry}
        if item["kind"] == "decision" and item["status"] == "accepted":
            if item["topic"] not in bundle["open_decisions"]:
                result["active_decisions"].append(short)
        elif item["kind"] == "checkpoint":
            result.setdefault("checkpoint", short)
        elif item["kind"] == "issue":
            result["open_issues"].append(short)
        elif item["kind"] == "lesson":
            lessons.add(rid)
        if direct and item["kind"] not in {"decision", "lesson"} and len(result["task_records"]) < 8:
            result["task_records"].append(short)
    confirmed = []
    for lesson in memory.summarize_lessons(records, 2, True, compare_topics=False)["lessons"]:
        if lessons.intersection(lesson["events"]):
            confirmed.append({k: lesson[k] for k in ("topic", "summary", "confirmations", "promotable")})
    return result, confirmed[:5]


def render_bounded(packet, render):
    """Budget the complete wire representation, including metadata and final newline."""
    budget = packet["budget_tokens"]
    omitted = Counter(packet.pop("selection_omissions"))
    stats = packet["context_usage"] = {"estimated_tokens": 0, "omitted": omitted}

    def encode():
        for _ in range(4):
            output = render(packet).rstrip("\n") + "\n"
            estimate = (len(output) + 3) // 4
            if stats["estimated_tokens"] == estimate:
                return output
            stats["estimated_tokens"] = estimate
        raise ValueError("Cannot establish packet size")

    def fits():
        return len(encode()) <= budget * 4

    if omitted or not fits():
        stats["expand"] = "Open read_first and task.path, run context-for on affected files or increase --budget"
    if fits():
        return encode()
    # Keep task identity, constraints, decisions, issues, checkpoint, verification and source pointers.
    for key in ("path_scoped_docs", "matching_solutions", "confirmed_lessons", "matching_wiki", "repo_map",
                "task_records", "stale_evidence", "upstream_specs"):
        group = packet if key in packet else packet.get("memory") or {}
        if not group.get(key):
            continue
        if key == "repo_map":
            group[key] = None
            omitted[key] += 1
        else:
            items = group[key]
            group[key] = []
            omitted[key] = len(items)
            if fits():
                lo, hi = 0, len(items) - 1
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    group[key] = items[:mid]
                    omitted[key] = len(items) - mid
                    if fits():
                        lo = mid
                    else:
                        hi = mid - 1
                group[key] = items[:lo]
                omitted[key] = len(items) - lo
        if fits():
            return encode()
    output = encode()
    raise ValueError(f"Mandatory context requires --budget of at least {(len(output) + 3) // 4} estimated tokens. "
                     "Increase the budget or split this task.")
