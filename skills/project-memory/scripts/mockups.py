"""Portable prototype inventory, evidence and approval fingerprints. Never execute preview code here."""
from __future__ import annotations

import hashlib
import json
import re
import struct

WEIGHTS = dict(task=15, hierarchy=15, typography=10, spacing=10, identity=10, consistency=10,
               responsive=10, interaction=10, accessibility=5, content=5)
IDENT = r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and value.strip().lower() not in ('', 'todo', 'tbd', '…', '(unknown)')


def document(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(data, dict), f"Expected object in {path.name}")
    return data


def fingerprint(folder, evidence=False):
    """Bind relative names and bytes. Exclude generated evidence from the render target."""
    digest = hashlib.sha256()
    require(folder.is_dir() and not folder.is_symlink(), "Missing or unsafe mockup folder")
    for path in sorted(folder.rglob('*'), key=lambda p: p.relative_to(folder).as_posix()):
        require(not path.is_symlink(), "Replace symbolic links in mockups")
        rel = path.relative_to(folder).as_posix()
        if path.is_dir() or (not evidence and rel.startswith("reviews/")):
            continue
        require(path.is_file(), "Unexpected mockup entry")
        digest.update(rel.encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return "sha256:" + digest.hexdigest()


def inventory(folder, generating=False):
    """Return the declared suite and each expected (screen, width, state, theme) tuple."""
    data = document(folder / "manifest.json")
    screens = data.get("screens")
    require(data.get("scope") in ("guide", "full", "focused"), "Choose guide, full or focused scope")
    require(isinstance(screens, list) and screens, "Declare screens")
    themes = data.get('themes', ['light'])
    require(isinstance(themes, list) and themes and all(t in ('light', 'dark') for t in themes), "Invalid themes")
    ids, files, matrix = set(), set(), []
    for s in screens:
        require(isinstance(s, dict) and all(label(s.get(k)) for k in
                ('id', 'title', 'requirement', 'journey', 'file')), "Complete screen, requirement and journey")
        key, file = s['id'], s['file']
        require(re.fullmatch(IDENT, key) and key not in ids, "Invalid or duplicate view ID")
        require(re.fullmatch(r'(screens|components)/[A-Za-z0-9_-]+\.html', file) and file not in files,
                f"{key} needs a unique local HTML file")
        ids.add(key)
        files.add(file)
        require((folder / file).is_file() and (folder / file).stat().st_size, f"Missing screen {key} ({file})")
        states, widths = s.get('states'), s.get('widths')
        require(isinstance(states, list) and "happy" in states and all(isinstance(x, str) and
                re.fullmatch(IDENT, x) for x in states) and len(states) == len(set(states)), f"Invalid states on {key}")
        require(isinstance(widths, list) and widths and all(type(w) is int and 280 <= w <= 3840 for w in widths)
                and len(widths) == len(set(widths)), f"Invalid widths on {key}")
        require(label(data.get("single_platform_reason")) or {375, 768, 1440} <= set(widths),
                f"Missing responsive widths on {key}")
        actions = s.get('actions')
        require(isinstance(actions, list) and (actions or (data["scope"] != "full" and label(s.get("static_reason")))),
                f"Declare interactions on {key}")
        for a in actions:
            require(isinstance(a, dict) and label(a.get("click")) and label(a.get("expect"))
                    and a.get("state", "happy") in states, f"Declare action and visible result on {key}")
            overrides = a.get("click_by_width", {})
            require(isinstance(overrides, dict) and all(k in {str(w) for w in widths} and label(v)
                                                      for k, v in overrides.items()),
                    f"Invalid responsive action selector on {key}")
        matrix.extend((key, w, state, t) for w in widths for state in states for t in themes)
    require(len(matrix) == len(set(matrix)), "Duplicate render cases")
    for s in screens:
        for a in s["actions"]:
            require(a.get("to", s["id"]) in ids, f"Unknown destination from {s['id']}")
    if not generating:
        for category in ("screens", "components"):
            for file in sorted((folder / category).glob("*.html")):
                rel = file.relative_to(folder).as_posix()
                require(rel in files or rel == "components/index.html", f"Undeclared preview {rel}")
        for file in ("tokens.css", "preview-chrome.js", "index.html"):
            require((folder / file).is_file() and (folder / file).stat().st_size, f"Missing {file}")
        index = (folder / "index.html").read_text(encoding="utf-8")
        for file in sorted(files):
            require(re.search(r"""href=["']""" + re.escape(file) + r"""["']""", index), f"Unlisted screen {file}")
    return data, matrix


def valid_capture(raw, width):
    """Require a PNG with a matching logical width and image data, including for manual reviews."""
    return (len(raw) > 57 and raw.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')
            and struct.unpack(">I", raw[16:20])[0] == width and int.from_bytes(raw[20:24], "big") > 0
            and b'IDAT' in raw[33:] and raw.endswith(b'IEND\xaeB`\x82'))


def verify_evidence(folder, revision, matrix):
    report = document(folder / "reviews/verification.json")
    require(report.get('revision') == revision and report.get("status") == "passed"
            and report.get("method") in ("browser", "manual") and report.get("static") == "passed"
            and report.get('errors') == [], "Refresh successful static and browser evidence")
    if report["method"] == "manual":
        require(label(report.get("browser")) and report.get("interactions_checked") is True,
                "Refresh witnessed browser interaction evidence")
        require(label(report.get('by')) and label(report.get('observations')), "Identify manual verifier and observations")
    shots = report.get('cases')
    require(isinstance(shots, list) and len(shots) == len(matrix), "Incomplete browser evidence")
    seen = set()
    for expected, shot in zip(matrix, shots):
        name = "-".join(map(str, expected)) + ".png"
        require(isinstance(shot, dict) and shot.get('target') == list(expected) and shot.get('image') == name
                and shot.get('passed') is True, f"Verify {name}")
        raw = (folder / "reviews/screenshots" / name).read_bytes()
        require(valid_capture(raw, expected[1]) and hashlib.sha256(raw).hexdigest() == shot.get("sha256"),
                f"Refresh screenshot {name}")
        identity = (expected[0], expected[1], expected[3], shot["sha256"])
        require(identity not in seen, f"Indistinguishable state in {name}")
        seen.add(identity)
    return hashlib.sha256((folder / "reviews/verification.json").read_bytes()).hexdigest()


def review_score(review):
    ratings = review.get("ratings")
    require(isinstance(ratings, dict) and set(ratings) == set(WEIGHTS) and
            all(type(x) is int and 0 <= x <= WEIGHTS[k] for k, x in ratings.items()), "Complete visual ratings")
    return sum(ratings.values())


def inspect_suite(root, doc, work, expected):
    """Attach a bundle digest before owner verification. Return actionable progress even on failure."""
    meta = doc["meta"]
    status = {"required": len(expected), "generated": 0, "verified": 0}
    skill = "create-mockup"
    try:
        path = meta.get("x-sdlc-mockup", "docs/mockups")
        require(isinstance(path, str) and re.fullmatch(r'docs/mockups(?:/[A-Za-z0-9_-]+)?', path),
                "Use docs/mockups or a named suite below it")
        status["path"] = path
        folder = root / path
        require(folder.resolve() == root.resolve() / path, "Use a local mockup folder")
        doc["prototype_digest"] = fingerprint(folder, evidence=True)
        data, matrix = inventory(folder)
        require(work and data.get("work") == work, "Manifest must match work ID")
        ids = {s['id'] for s in data["screens"]}
        status.update(generated=len(ids), scope=data["scope"])
        require(expected and ids == expected, "Match x-sdlc-views to manifest. Missing " +
                ", ".join(sorted(expected - ids)) + " / extra " + ", ".join(sorted(ids - expected)))
        revision = fingerprint(folder)
        skill = "verify-mockup"
        proof = verify_evidence(folder, revision, matrix)
        status["verified"] = len(ids)
        skill = "review-mockup"
        review = document(folder / "reviews/review.json")
        require(review.get("verification") == proof and label(review.get("reviewer")) and
                label(review.get("observations")) and review.get("blockers") == [] and
                review.get("checked_views") == sorted(ids), "Resolve findings and review current evidence")
        status["score"] = review_score(review)
        require(status["score"] >= 90 or label(review.get("owner_exception")),
                "Refine below 90 or record an explicit owner exception")
        return status, None, "create-mockup"
    except OSError as exc:
        name = str(exc.filename or "suite").replace(chr(92), "/").split("/")[-1]
        return status, f"Missing or unreadable {name}. Run {skill} for the selected views.", skill
    except (ValueError, TypeError) as exc:
        return status, str(exc), skill
