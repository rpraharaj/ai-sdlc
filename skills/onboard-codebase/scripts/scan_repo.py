#!/usr/bin/env python3
"""Build a deterministic, read-only structural and dependency graph for a repository.

Standard-library only. Discovers packages/services, module imports, God Nodes,
subsystem clusters, surprising cross-boundary edges, schemas/contracts, CI vs
README command drift, and Git churn hotspots without reading secret files.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path, PurePosixPath


SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "out",
    "target", ".next", ".nuxt", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".eggs",
    "coverage", ".cache", ".turbo", ".nx", ".agents", ".claude", ".cursor",
    ".kiro", ".gemini", ".idea", ".vscode",
}

GENERATED_MARKERS = {
    "dist", "build", "out", "target", "generated", "gen", "__generated__",
    "migrations_generated", ".next", ".nuxt", "vendor",
}

CODE_EXTS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
}

MANIFEST_FILES = {
    "package.json": "node",
    "pnpm-workspace.yaml": "node-workspace",
    "pyproject.toml": "python",
    "setup.py": "python",
    "requirements.txt": "python",
    "go.mod": "go",
    "go.work": "go-workspace",
    "Cargo.toml": "rust",
    "pom.xml": "java-maven",
    "build.gradle": "java-gradle",
    "build.gradle.kts": "kotlin-gradle",
    "settings.gradle": "gradle-workspace",
    "settings.gradle.kts": "gradle-workspace",
    "Gemfile": "ruby",
    "composer.json": "php",
    "Dockerfile": "container",
    "docker-compose.yml": "compose",
    "docker-compose.yaml": "compose",
    "compose.yml": "compose",
    "compose.yaml": "compose",
    "wrangler.toml": "cloudflare-workers",
    "wrangler.json": "cloudflare-workers",
    "wrangler.jsonc": "cloudflare-workers",
    "serverless.yml": "serverless",
    "serverless.yaml": "serverless",
    "Makefile": "make",
    "nx.json": "nx-workspace",
    "turbo.json": "turbo-workspace",
}

SCHEMA_EXTS = {".sql", ".proto", ".graphql", ".gql", ".prisma"}
DOC_HOME_CANDIDATES = ("docs", "doc", "adr", "adrs", "rfcs", "architecture", "specs")

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[^'"]+?\s+from\s+)?|export\s+[^'"]+?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]"""
)
GO_IMPORT_SINGLE_RE = re.compile(r'^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', re.M)
GO_IMPORT_BLOCK_RE = re.compile(r"import\s*\((.*?)\)", re.S)
GO_QUOTED_RE = re.compile(r'"([^"]+)"')
RUST_MOD_RE = re.compile(r"^\s*(?:pub\s+)?(?:mod|use)\s+([A-Za-z0-9_:]+)", re.M)
JAVA_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([A-Za-z0-9_.]+);?", re.M)
CSHARP_USING_RE = re.compile(r"^\s*using\s+(?:static\s+)?([A-Za-z0-9_.]+);", re.M)
RUBY_REQ_RE = re.compile(r"""^\s*require(?:_relative)?\s+['"]([^'"]+)['"]""", re.M)
PHP_USE_RE = re.compile(r"^\s*use\s+([A-Za-z0-9_\\]+);", re.M)
JSONC_COMMENT_RE = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
README_CMD_RE = re.compile(
    r"(?:`|^ {0,3})(?:(?:\$\s*)?((?:npm|pnpm|yarn|bun|pytest|python3?|go\s+(?:test|build|run|vet)|cargo\s+(?:test|build|check|clippy|run)|make\s+[a-z0-9_-]+|mvn|gradle|\./gradlew|uv|poetry)\b[^\n`;&|]{0,80}))",
    re.M,
)
CI_RUN_RE = re.compile(r"^\s*-?\s*run:\s*['\"]?([^\n#'\"]+)['\"]?", re.M)
ENV_KEY_RE = re.compile(r"^\s*([A-Z][A-Z0-9_]{1,63})\s*=", re.M)
TEST_FILE_RE = re.compile(r"(?:^|/)(?:test_[^/]+|[^/]+_test\.[^/]+|[^/]+\.(?:test|spec)\.[^/]+|tests?/.*)$", re.I)


def is_secret_path(path: Path) -> bool:
    name = path.name.lower()
    return (
        ((name == ".env" or name.startswith(".env.")) and name != ".env.example")
        or path.suffix.lower() in {".pem", ".p12", ".pfx", ".key", ".keystore"}
        or name in {
            "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials",
            "credentials.json", "secrets.json", "keystore",
        }
    )


def posix_rel(path: Path, root: Path) -> str:
    return PurePosixPath(*path.relative_to(root).parts).as_posix()


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_read_text(path: Path, limit_bytes: int = 512_000) -> str | None:
    if is_secret_path(path) or path.is_symlink() or not path.is_file():
        return None
    try:
        data = path.read_bytes()[:limit_bytes]
        if b"\x00" in data[:4096]:
            return None
        return data.decode("utf-8", errors="replace")
    except OSError:
        return None


def walk_files(root: Path, scope: str | None = None, max_files: int = 5000) -> tuple[list[Path], list[str], bool]:
    base = (root / scope).resolve() if scope else root
    if not base.is_relative_to(root) or not base.is_dir():
        raise ValueError(f"scope must be an existing directory inside the repository: {scope}")
    files: list[Path] = []
    generated_dirs: list[str] = []
    truncated = False
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        current = Path(dirpath)
        kept = []
        for d in sorted(dirnames):
            full = current / d
            if full.is_symlink():
                continue
            if d in GENERATED_MARKERS:
                generated_dirs.append(posix_rel(full, root))
            if d in SKIP_DIRS:
                continue
            kept.append(d)
        dirnames[:] = kept
        for fname in sorted(filenames):
            full = current / fname
            if full.is_symlink() or is_secret_path(full):
                continue
            files.append(full)
            if len(files) >= max_files:
                truncated = True
                return files, sorted(set(generated_dirs)), truncated
    return files, sorted(set(generated_dirs)), truncated


def extract_python_imports(text: str, rel: str) -> list[tuple[str, str]]:
    """Return list of (target_hint, confidence)."""
    out: list[tuple[str, str]] = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out
    pkg_parts = PurePosixPath(rel).parts[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.append((alias.name, "EXTRACTED"))
        elif isinstance(node, ast.ImportFrom):
            base_parts: list[str] = []
            if node.level and node.level > 0:
                up = len(pkg_parts) - (node.level - 1)
                base_parts = list(pkg_parts[: max(up, 0)])
                if node.module:
                    base_parts.extend(node.module.split("."))
            elif node.module:
                base_parts = node.module.split(".")
            if base_parts:
                base = ".".join(base_parts)
                out.append((base, "EXTRACTED"))
                for alias in node.names:
                    if alias.name != "*":
                        out.append((f"{base}.{alias.name}", "EXTRACTED"))
    return out


def extract_regex_imports(text: str, lang: str, rel: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if lang in {"javascript", "typescript"}:
        for match in JS_IMPORT_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "go":
        for match in GO_IMPORT_SINGLE_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
        for block in GO_IMPORT_BLOCK_RE.finditer(text):
            for q in GO_QUOTED_RE.finditer(block.group(1)):
                out.append((q.group(1), "EXTRACTED"))
    elif lang == "rust":
        for match in RUST_MOD_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang in {"java", "kotlin"}:
        for match in JAVA_IMPORT_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "csharp":
        for match in CSHARP_USING_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "ruby":
        for match in RUBY_REQ_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "php":
        for match in PHP_USE_RE.finditer(text):
            out.append((match.group(1).replace("\\", "/"), "EXTRACTED"))
    return out


def load_ts_aliases(root: Path, files: list[Path]) -> list[tuple[str, str, str]]:
    """Return list of (scope_dir, alias_prefix, target_prefix) from tsconfig/jsconfig paths."""
    aliases: list[tuple[str, str, str]] = []
    for path in files:
        if path.name not in {"tsconfig.json", "tsconfig.base.json", "jsconfig.json"}:
            continue
        text = safe_read_text(path)
        if not text:
            continue
        cleaned = TRAILING_COMMA_RE.sub(r"\1", JSONC_COMMENT_RE.sub("", text))
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            continue
        opts = data.get("compilerOptions") if isinstance(data, dict) else None
        if not isinstance(opts, dict) or not isinstance(opts.get("paths"), dict):
            continue
        cfg_dir = PurePosixPath(posix_rel(path, root)).parent
        base_url = opts.get("baseUrl", ".") if isinstance(opts.get("baseUrl"), str) else "."
        base = cfg_dir / base_url if base_url != "." else cfg_dir
        base_str = "" if base.as_posix() == "." else base.as_posix().rstrip("/") + "/"
        scope_dir = "" if cfg_dir.as_posix() == "." else cfg_dir.as_posix()
        for pat, targets in opts["paths"].items():
            if not isinstance(pat, str) or not isinstance(targets, list) or not targets:
                continue
            target = targets[0]
            if not isinstance(target, str):
                continue
            alias_prefix = pat.rstrip("*")
            target_prefix = (base_str + target.lstrip("./").rstrip("*")).lstrip("/")
            aliases.append((scope_dir, alias_prefix, target_prefix))
    # Prefer longest scope_dir and longest alias_prefix first
    aliases.sort(key=lambda item: (-len(item[0]), -len(item[1])))
    return aliases


def build_module_lookup(code_rels: list[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    exact: dict[str, str] = {}
    by_stem: dict[str, list[str]] = defaultdict(list)
    for rel in code_rels:
        p = PurePosixPath(rel)
        no_ext = p.with_suffix("").as_posix()
        exact[rel] = rel
        exact[no_ext] = rel
        dotted = no_ext.replace("/", ".")
        exact[dotted] = rel
        if p.stem in {"__init__", "index", "mod"}:
            parent_posix = p.parent.as_posix()
            if parent_posix != ".":
                exact[parent_posix] = rel
                exact[parent_posix.replace("/", ".")] = rel
        parts = p.parts
        # Strip leading src/ or lib/ or Maven/Gradle src/main/{kotlin,java} prefixes
        for marker in (("src", "main", "kotlin"), ("src", "main", "java"), ("src", "test", "kotlin"), ("src", "test", "java")):
            for idx in range(len(parts) - len(marker)):
                if parts[idx:idx + len(marker)] == marker and idx + len(marker) < len(parts):
                    trimmed = PurePosixPath(*parts[idx + len(marker):]).with_suffix("").as_posix()
                    exact.setdefault(trimmed, rel)
                    exact.setdefault(trimmed.replace("/", "."), rel)
        if len(parts) > 1 and parts[0] in {"src", "lib", "app"}:
            trimmed = PurePosixPath(*parts[1:]).with_suffix("").as_posix()
            exact.setdefault(trimmed, rel)
            exact.setdefault(trimmed.replace("/", "."), rel)
        by_stem[p.stem].append(rel)
    return exact, by_stem


def resolve_import(source_rel: str, raw: str, lang: str, exact: dict[str, str],
                   by_stem: dict[str, list[str]],
                   ts_aliases: list[tuple[str, str, str]] | None = None) -> tuple[str | None, str]:
    src_parent = PurePosixPath(source_rel).parent
    if lang in {"javascript", "typescript"} and ts_aliases and not raw.startswith("."):
        for scope_dir, alias_prefix, target_prefix in ts_aliases:
            if scope_dir and not source_rel.startswith(scope_dir + "/"):
                continue
            if raw.startswith(alias_prefix):
                mapped = target_prefix + raw[len(alias_prefix):]
                stripped = re.sub(r"\.(?:js|mjs|cjs|ts|tsx|jsx)$", "", mapped)
                if mapped in exact:
                    return exact[mapped], "EXTRACTED"
                if stripped in exact:
                    return exact[stripped], "EXTRACTED"
    if lang in {"javascript", "typescript"} and raw.startswith("."):
        parts: list[str] = list(src_parent.parts) if src_parent.as_posix() != "." else []
        for seg in raw.split("/"):
            if seg in {"", "."}:
                continue
            if seg == "..":
                if parts:
                    parts.pop()
            else:
                parts.append(seg)
        candidate = "/".join(parts)
        if candidate in exact:
            return exact[candidate], "EXTRACTED"
        stripped = re.sub(r"\.(?:js|mjs|cjs|ts|tsx|jsx)$", "", candidate)
        if stripped in exact:
            return exact[stripped], "EXTRACTED"
        return None, "EXTRACTED"
    if raw in exact:
        return exact[raw], "EXTRACTED"
    slash = raw.replace(".", "/").replace("::", "/")
    if slash in exact:
        return exact[slash], "EXTRACTED"
    # Try suffix matching for Go/Java/Rust internal crate imports
    tail = raw.replace("::", "/").replace(".", "/").split("/")[-1]
    if tail in by_stem and len(by_stem[tail]) == 1 and by_stem[tail][0] != source_rel:
        if raw.startswith(("crate::", "super::", "self::")) or "/" in raw:
            return by_stem[tail][0], "INFERRED"
    return None, "EXTRACTED"


def parse_manifests_and_ci(root: Path, files: list[Path]) -> dict:
    packages: list[dict] = []
    ci_files: list[str] = []
    ci_commands: list[dict] = []
    manifest_commands: list[dict] = []
    readme_commands: list[dict] = []
    env_keys: list[dict] = []
    schemas: list[dict] = []
    doc_homes: list[str] = []
    graphify_reports: list[str] = []
    iac_files: list[str] = []

    for path in files:
        rel = posix_rel(path, root)
        name = path.name
        parts = PurePosixPath(rel).parts

        if parts and parts[0].lower() in DOC_HOME_CANDIDATES and parts[0] not in doc_homes:
            doc_homes.append(parts[0])
        if name == "GRAPH_REPORT.md":
            graphify_reports.append(rel)

        if name in MANIFEST_FILES or path.suffix.lower() in {".csproj", ".sln"}:
            pkg_dir = PurePosixPath(rel).parent.as_posix()
            kind = MANIFEST_FILES.get(name, "dotnet")
            pkg_info: dict = {
                "path": pkg_dir,
                "manifest": rel,
                "kind": kind,
                "confidence": "EXTRACTED",
            }
            text = safe_read_text(path)
            if name == "package.json" and text:
                try:
                    data = json.loads(text)
                    if isinstance(data, dict):
                        if isinstance(data.get("name"), str):
                            pkg_info["name"] = data["name"]
                        if "workspaces" in data:
                            pkg_info["workspace"] = True
                        scripts = data.get("scripts")
                        if isinstance(scripts, dict):
                            for key, cmd in sorted(scripts.items()):
                                if key in {"test", "lint", "typecheck", "build", "dev", "start", "check", "format"} and isinstance(cmd, str):
                                    manifest_commands.append({
                                        "source": rel, "directory": pkg_dir, "kind": key,
                                        "command": f"npm run {key}", "raw": cmd[:120], "confidence": "EXTRACTED",
                                    })
                except json.JSONDecodeError:
                    pkg_info["confidence"] = "AMBIGUOUS"
            elif name == "Makefile" and text:
                for match in re.finditer(r"^([a-zA-Z0-9_-]+):", text, re.M):
                    target = match.group(1)
                    if target in {"test", "lint", "check", "build", "run", "dev", "format", "typecheck", "deploy", "release"}:
                        manifest_commands.append({
                            "source": rel, "directory": pkg_dir, "kind": target,
                            "command": f"make {target}", "confidence": "EXTRACTED",
                        })
            elif name == "pyproject.toml" and text:
                if "pytest" in text:
                    manifest_commands.append({
                        "source": rel, "directory": pkg_dir, "kind": "test",
                        "command": "pytest", "confidence": "INFERRED",
                    })
            packages.append(pkg_info)

        if (len(parts) >= 3 and parts[0] == ".github" and parts[1] == "workflows" and path.suffix in {".yml", ".yaml"}) or name in {".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", ".circleci"}:
            ci_files.append(rel)
            text = safe_read_text(path)
            if text:
                for match in CI_RUN_RE.finditer(text):
                    cmd = match.group(1).strip()
                    if cmd and not cmd.startswith(("|", ">")):
                        ci_commands.append({"source": rel, "command": cmd[:140], "confidence": "EXTRACTED"})

        if name.lower().startswith("readme") and path.suffix.lower() in {".md", ".rst", ".txt"}:
            text = safe_read_text(path)
            if text:
                for match in README_CMD_RE.finditer(text):
                    readme_commands.append({"source": rel, "command": match.group(1).strip(), "confidence": "INFERRED"})

        if name == ".env.example":
            text = safe_read_text(path)
            if text:
                keys = sorted(set(ENV_KEY_RE.findall(text)))
                if keys:
                    env_keys.append({"source": rel, "keys": keys, "confidence": "EXTRACTED"})

        if path.suffix.lower() in SCHEMA_EXTS or (
            path.suffix.lower() in {".yml", ".yaml", ".json"}
            and any(tok in name.lower() for tok in ("openapi", "swagger", "asyncapi"))
        ):
            schemas.append({"path": rel, "kind": path.suffix.lstrip(".") or "spec", "confidence": "EXTRACTED"})

        if path.suffix.lower() in {".tf", ".tfvars"} or name in {"Dockerfile", "docker-compose.yml", "docker-compose.yaml", "Chart.yaml"}:
            iac_files.append(rel)

    # Detect README vs CI drift (simple command mismatch signal)
    ci_cmd_set = {c["command"] for c in ci_commands}
    readme_cmd_set = {c["command"] for c in readme_commands}
    drift: list[dict] = []
    if ci_cmd_set and readme_cmd_set:
        only_ci = sorted(ci_cmd_set - readme_cmd_set)[:10]
        only_readme = sorted(readme_cmd_set - ci_cmd_set)[:10]
        if only_ci or only_readme:
            drift.append({
                "status": "AMBIGUOUS",
                "ci_only": only_ci,
                "readme_only": only_readme,
                "note": "CI and README list different commands; prefer CI and confirm with owner.",
            })

    return {
        "packages": packages,
        "ci_files": sorted(ci_files),
        "ci_commands": ci_commands[:40],
        "manifest_commands": manifest_commands[:40],
        "readme_commands": readme_commands[:25],
        "command_drift": drift,
        "env_example_keys": env_keys,
        "schemas": schemas[:50],
        "iac_files": sorted(iac_files)[:40],
        "doc_homes": sorted(doc_homes),
        "existing_graphify_reports": sorted(graphify_reports),
    }


def git_hotspots(root: Path, scope: str | None = None, limit: int = 12) -> list[dict]:
    args = ["git", "--no-optional-locks", "log", "-n", "200", "--name-only", "--pretty=format:"]
    if scope:
        args.extend(["--", scope])
    try:
        res = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=15)
        if res.returncode != 0:
            return []
    except (OSError, subprocess.SubprocessError):
        return []
    counts: Counter[str] = Counter()
    for line in res.stdout.splitlines():
        item = line.strip()
        if not item:
            continue
        p = root / item
        if p.is_file() and not is_secret_path(p) and not any(part in SKIP_DIRS for part in PurePosixPath(item).parts):
            counts[item] += 1
    return [{"path": p, "commits": c, "confidence": "EXTRACTED"} for p, c in counts.most_common(limit)]


def area_key(rel: str) -> str:
    parts = PurePosixPath(rel).parts
    if len(parts) <= 1:
        return "(root)"
    if parts[0] in {"packages", "apps", "services", "libs", "modules", "src"} and len(parts) >= 3:
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


def detect_clusters(nodes: list[str], edges: list[dict]) -> list[dict]:
    """Deterministic label-propagation / connected-component subsystem clustering."""
    adj: dict[str, set[str]] = defaultdict(set)
    for n in nodes:
        adj[n] = set()
    for e in edges:
        u, v = e["from"], e["to"]
        if u in adj and v in adj:
            adj[u].add(v)
            adj[v].add(u)
    visited: set[str] = set()
    clusters: list[dict] = []
    for n in sorted(nodes):
        if n in visited:
            continue
        comp: list[str] = []
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nxt in sorted(adj[cur]):
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        if len(comp) == 1 and not adj[comp[0]]:
            continue
        areas = Counter(area_key(item) for item in comp)
        dominant = areas.most_common(1)[0][0]
        clusters.append({
            "label": dominant,
            "size": len(comp),
            "areas": dict(areas.most_common(5)),
            "sample_nodes": sorted(comp)[:8],
        })
    clusters.sort(key=lambda c: (-c["size"], c["label"]))
    return clusters[:15]


def scan_repository(root: Path, scope: str | None = None, cache_path: Path | None = None,
                    write_cache: bool = False) -> dict:
    cached_files: dict[str, dict] = {}
    if cache_path and cache_path.is_file() and not cache_path.is_symlink():
        try:
            prev = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(prev, dict) and isinstance(prev.get("file_index"), dict):
                cached_files = prev["file_index"]
        except (OSError, json.JSONDecodeError):
            cached_files = {}

    files, generated_dirs, truncated = walk_files(root, scope)
    languages: Counter[str] = Counter()
    code_files: list[tuple[Path, str, str]] = []
    test_areas: Counter[str] = Counter()
    code_areas: Counter[str] = Counter()
    file_index: dict[str, dict] = {}

    for path in files:
        rel = posix_rel(path, root)
        ext = path.suffix.lower()
        lang = CODE_EXTS.get(ext)
        if lang:
            languages[lang] += 1
            code_files.append((path, rel, lang))
            a = area_key(rel)
            if TEST_FILE_RE.search(rel):
                test_areas[a] += 1
            else:
                code_areas[a] += 1

    code_rels = [rel for _, rel, _ in code_files]
    exact, by_stem = build_module_lookup(code_rels)
    ts_aliases = load_ts_aliases(root, files)

    edges: list[dict] = []
    external_imports: Counter[str] = Counter()
    seen_edges: set[tuple[str, str]] = set()
    cache_hits = 0

    for path, rel, lang in code_files:
        sha = file_digest(path)
        prev_entry = cached_files.get(rel)
        if prev_entry and prev_entry.get("sha256") == sha and isinstance(prev_entry.get("raw_imports"), list):
            raw_imports = [(item[0], item[1]) for item in prev_entry["raw_imports"]]
            cache_hits += 1
        else:
            text = safe_read_text(path) or ""
            raw_imports = (
                extract_python_imports(text, rel)
                if lang == "python"
                else extract_regex_imports(text, lang, rel)
            )
        file_index[rel] = {"sha256": sha, "lang": lang, "raw_imports": [[r, c] for r, c in raw_imports]}
        for raw, conf in raw_imports:
            target, resolved_conf = resolve_import(rel, raw, lang, exact, by_stem, ts_aliases)
            if target and target != rel:
                if (rel, target) not in seen_edges:
                    seen_edges.add((rel, target))
                    edges.append({
                        "from": rel,
                        "to": target,
                        "relation": "imports",
                        "confidence": resolved_conf if conf == "EXTRACTED" else conf,
                    })
            elif not raw.startswith("."):
                top_pkg = raw.split("/")[0].split(".")[0].split("::")[0]
                if top_pkg:
                    external_imports[top_pkg] += 1

    in_deg: Counter[str] = Counter()
    out_deg: Counter[str] = Counter()
    surprising: list[dict] = []
    area_edges: Counter[tuple[str, str]] = Counter()
    for e in edges:
        out_deg[e["from"]] += 1
        in_deg[e["to"]] += 1
        a_from, a_to = area_key(e["from"]), area_key(e["to"])
        if a_from != a_to:
            area_edges[(a_from, a_to)] += 1
            if not TEST_FILE_RE.search(e["from"]):
                surprising.append({
                    "from": e["from"],
                    "to": e["to"],
                    "from_area": a_from,
                    "to_area": a_to,
                    "confidence": e["confidence"],
                })

    # Rank God Nodes (highest fan-in first, then total degree)
    god_nodes = sorted(
        [
            {
                "node": n,
                "area": area_key(n),
                "in_degree": in_deg[n],
                "out_degree": out_deg[n],
                "total_degree": in_deg[n] + out_deg[n],
                "confidence": "EXTRACTED",
            }
            for n in code_rels
            if in_deg[n] + out_deg[n] > 0
        ],
        key=lambda item: (-item["in_degree"], -item["total_degree"], item["node"]),
    )[:15]

    untested_areas = sorted(a for a, cnt in code_areas.items() if cnt >= 2 and test_areas[a] == 0)
    clusters = detect_clusters(code_rels, edges)
    meta = parse_manifests_and_ci(root, files)
    hotspots = git_hotspots(root, scope)

    # Sort surprising edges: prefer rare cross-area bridges (lowest area_edges count = most surprising)
    surprising.sort(key=lambda s: (area_edges[(s["from_area"], s["to_area"])], s["from"], s["to"]))

    report = {
        "root": root.name,
        "scope": scope or ".",
        "truncated": truncated,
        "summary": {
            "files_scanned": len(files),
            "code_files": len(code_files),
            "internal_edges": len(edges),
            "languages": dict(languages.most_common()),
            "cache_hits": cache_hits,
            "areas": sorted(set(code_areas) | set(test_areas)),
        },
        "god_nodes": god_nodes,
        "clusters": clusters,
        "surprising_connections": surprising[:15],
        "area_edges": [
            {"from": a, "to": b, "weight": w, "confidence": "EXTRACTED"}
            for (a, b), w in area_edges.most_common(30)
        ],
        "untested_areas": untested_areas,
        "generated_dirs": generated_dirs,
        "hotspots": hotspots,
        **meta,
        "nodes": code_rels,
        "edges": edges,
        "top_external_imports": dict(external_imports.most_common(20)),
    }

    if write_cache and cache_path:
        resolved_cache = cache_path.resolve()
        if not resolved_cache.is_relative_to(root):
            raise ValueError("cache path must stay inside the repository")
        resolved_cache.parent.mkdir(parents=True, exist_ok=True)
        resolved_cache.write_text(
            json.dumps({"scope": scope or ".", "file_index": file_index}, indent=2) + "\n",
            encoding="utf-8",
        )
    return report


def compute_impact(graph: dict, target: str, hops: int = 2) -> dict:
    nodes = set(graph["nodes"])
    if target not in nodes:
        matches = [n for n in sorted(nodes) if n.endswith(target)]
        if len(matches) == 1:
            target = matches[0]
        else:
            raise ValueError(f"target not found in scanned code graph: {target}")
    rev: dict[str, list[tuple[str, str]]] = defaultdict(list)
    fwd: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for e in graph["edges"]:
        fwd[e["from"]].append((e["to"], e["confidence"]))
        rev[e["to"]].append((e["from"], e["confidence"]))

    def bfs(adj: dict[str, list[tuple[str, str]]]) -> list[dict]:
        seen = {target}
        q = deque([(target, 0)])
        found = []
        while q:
            cur, depth = q.popleft()
            if depth >= hops:
                continue
            for nxt, conf in sorted(adj.get(cur, [])):
                if nxt not in seen:
                    seen.add(nxt)
                    found.append({"node": nxt, "hop": depth + 1, "area": area_key(nxt), "confidence": conf})
                    q.append((nxt, depth + 1))
        return found

    callers = bfs(rev)
    deps = bfs(fwd)
    god_set = {g["node"] for g in graph["god_nodes"][:5]}
    return {
        "target": target,
        "area": area_key(target),
        "is_god_node": target in god_set,
        "hops": hops,
        "impacted_dependents": callers,
        "dependencies": deps,
        "cross_area_dependents": sorted({c["area"] for c in callers if c["area"] != area_key(target)}),
    }


def shortest_path(graph: dict, start: str, end: str) -> dict:
    nodes = set(graph["nodes"])
    if start not in nodes or end not in nodes:
        raise ValueError("both start and end must be scanned code paths")
    adj: dict[str, list[str]] = defaultdict(list)
    for e in graph["edges"]:
        adj[e["from"]].append(e["to"])
    q = deque([(start, [start])])
    seen = {start}
    while q:
        cur, path = q.popleft()
        if cur == end:
            return {"found": True, "hops": len(path) - 1, "path": path, "confidence": "EXTRACTED"}
        for nxt in sorted(adj.get(cur, [])):
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt, path + [nxt]))
    return {"found": False, "path": [], "note": "no directed import path found"}


def render_mermaid(graph: dict, max_nodes: int = 30) -> str:
    lines = ["flowchart LR"]
    if graph["area_edges"]:
        areas = sorted({e["from"] for e in graph["area_edges"]} | {e["to"] for e in graph["area_edges"]})[:max_nodes]
        ids = {a: f"a{i}" for i, a in enumerate(areas)}
        for a in areas:
            clean = re.sub(r"[^a-zA-Z0-9_./ -]", " ", a)
            lines.append(f'    {ids[a]}["{clean}"]')
        for e in graph["area_edges"]:
            if e["from"] in ids and e["to"] in ids:
                lines.append(f'    {ids[e["from"]]} -->|"{e["weight"]} imports"| {ids[e["to"]]}')
        return "\n".join(lines)
    top_nodes = [g["node"] for g in graph["god_nodes"][:max_nodes]]
    ids = {n: f"n{i}" for i, n in enumerate(top_nodes)}
    for n in top_nodes:
        clean = re.sub(r"[^a-zA-Z0-9_./ -]", " ", n)
        lines.append(f'    {ids[n]}["{clean}"]')
    for e in graph["edges"]:
        if e["from"] in ids and e["to"] in ids:
            lines.append(f'    {ids[e["from"]]} -->|{e["relation"]}| {ids[e["to"]]}')
    return "\n".join(lines)


def render_markdown_report(graph: dict) -> str:
    s = graph["summary"]
    lines = [
        f"# Codebase graph report: {graph['root']}",
        "",
        f"- **Scope:** `{graph['scope']}`",
        f"- **Files scanned:** {s['files_scanned']} ({s['code_files']} code files, {s['internal_edges']} internal import edges){' [TRUNCATED]' if graph['truncated'] else ''}",
        f"- **Languages (EXTRACTED):** {', '.join(f'{k} ({v})' for k, v in s['languages'].items()) or 'none found'}",
        f"- **Existing doc homes (EXTRACTED):** {', '.join(graph['doc_homes']) or 'none found'}",
        f"- **CI configs (EXTRACTED):** {', '.join(graph['ci_files']) or 'none found'}",
        f"- **Schemas / contracts (EXTRACTED):** {', '.join(x['path'] for x in graph['schemas'][:10]) or 'none found'}",
        f"- **Generated / do-not-edit candidates (EXTRACTED):** {', '.join(graph['generated_dirs']) or 'none found'}",
        "",
        "## God Nodes (highest fan-in blast radius)",
        "",
        "| Module | Area | In-degree | Out-degree | Confidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    if graph["god_nodes"]:
        for g in graph["god_nodes"][:10]:
            lines.append(f"| `{g['node']}` | `{g['area']}` | {g['in_degree']} | {g['out_degree']} | {g['confidence']} |")
    else:
        lines.append("| (none) | n/a | 0 | 0 | EXTRACTED |")

    lines.extend(["", "## Subsystem clusters", ""])
    if graph["clusters"]:
        for c in graph["clusters"][:8]:
            lines.append(f"- **`{c['label']}`** ({c['size']} connected modules): {', '.join(f'`{n}`' for n in c['sample_nodes'][:5])}")
    else:
        lines.append("- No multi-file internal import clusters detected.")

    lines.extend(["", "## Surprising cross-boundary connections", ""])
    if graph["surprising_connections"]:
        for e in graph["surprising_connections"][:10]:
            lines.append(f"- `{e['from']}` (`{e['from_area']}`) → `{e['to']}` (`{e['to_area']}`) [{e['confidence']}]")
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Packages & manifests (EXTRACTED)", ""])
    if graph["packages"]:
        for p in graph["packages"][:20]:
            extra = f" ({p['name']})" if p.get("name") else ""
            lines.append(f"- `{p['path']}` — `{p['manifest']}` [{p['kind']}{extra}] ({p['confidence']})")
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Observed commands & drift", ""])
    if graph["ci_commands"]:
        lines.append("### From CI (EXTRACTED)")
        for c in graph["ci_commands"][:15]:
            lines.append(f"- `{c['command']}` (from `{c['source']}`)")
    if graph["manifest_commands"]:
        lines.append("### From manifests (EXTRACTED / INFERRED)")
        for c in graph["manifest_commands"][:15]:
            lines.append(f"- `{c['command']}` in `{c['directory']}` (from `{c['source']}`, {c['confidence']})")
    if graph["command_drift"]:
        lines.append("### CI vs README drift (AMBIGUOUS — confirm with owner)")
        for d in graph["command_drift"]:
            lines.append(f"- {d['note']}")
            if d["ci_only"]:
                lines.append(f"  - CI only: {', '.join(f'`{x}`' for x in d['ci_only'][:5])}")
            if d["readme_only"]:
                lines.append(f"  - README only: {', '.join(f'`{x}`' for x in d['readme_only'][:5])}")

    lines.extend(["", "## Risk signals & hotspots", ""])
    lines.append(f"- **Areas with code but no detected tests (INFERRED):** {', '.join(f'`{a}`' for a in graph['untested_areas']) or 'none'}")
    if graph["hotspots"]:
        lines.append("- **Highest Git churn (last 200 commits, EXTRACTED):** " + ", ".join(f"`{h['path']}` ({h['commits']})" for h in graph["hotspots"][:8]))
    if graph["env_example_keys"]:
        for e in graph["env_example_keys"]:
            lines.append(f"- **Config key names in `{e['source']}` (EXTRACTED, values never read):** {', '.join(e['keys'][:15])}")
    if graph["existing_graphify_reports"]:
        lines.append(f"- **Existing Graphify report detected (optional accelerator):** {', '.join(graph['existing_graphify_reports'])}")

    lines.extend(["", "## Area dependency diagram", "", "```mermaid", render_mermaid(graph), "```"])
    return "\n".join(lines) + "\n"


def repo_root(path: Path) -> Path:
    resolved = path.resolve()
    try:
        out = subprocess.run(
            ["git", "--no-optional-locks", "rev-parse", "--show-toplevel"],
            cwd=resolved, capture_output=True, text=True, timeout=10,
        )
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("scan", "report", "mermaid"):
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd(), help="repository directory")
        p.add_argument("--scope", help="optional subdirectory for incremental/monorepo onboarding")
        p.add_argument("--cache", type=Path, help="optional cache file path (e.g. .agents/cache/repo-graph.json)")
        p.add_argument("--write-cache", action="store_true", help="update the cache file after scanning (planner/implementer only)")
        if name == "scan":
            p.add_argument("--compact", action="store_true", help="token-lean minified JSON omitting full nodes/edges arrays")
        if name == "mermaid":
            p.add_argument("--max-nodes", type=int, default=30)

    imp = sub.add_parser("impact", help="compute upstream callers and downstream dependencies for a file")
    imp.add_argument("target", help="repo-relative path of the file to inspect")
    imp.add_argument("--root", type=Path, default=Path.cwd())
    imp.add_argument("--scope")
    imp.add_argument("--cache", type=Path)
    imp.add_argument("--hops", type=int, default=2)
    imp.add_argument("--compact", action="store_true")

    pth = sub.add_parser("path", help="find shortest directed import path between two files")
    pth.add_argument("source")
    pth.add_argument("target")
    pth.add_argument("--root", type=Path, default=Path.cwd())
    pth.add_argument("--scope")
    pth.add_argument("--cache", type=Path)
    pth.add_argument("--compact", action="store_true")

    args = parser.parse_args()
    try:
        root = repo_root(args.root)
        cache = args.cache
        if cache and not cache.is_absolute():
            cache = root / cache
        write_cache = getattr(args, "write_cache", False)
        compact = getattr(args, "compact", False)
        graph = scan_repository(root, scope=args.scope, cache_path=cache, write_cache=write_cache)
        if args.action == "scan":
            if compact:
                lean = {k: v for k, v in graph.items() if k not in {"nodes", "edges"}}
                print(json.dumps(lean, separators=(",", ":")))
            else:
                print(json.dumps(graph, indent=2))
        elif args.action == "report":
            print(render_markdown_report(graph), end="")
        elif args.action == "mermaid":
            print(render_mermaid(graph, max_nodes=args.max_nodes))
        elif args.action == "impact":
            if args.hops < 1:
                raise ValueError("--hops must be positive")
            out = compute_impact(graph, args.target, hops=args.hops)
            print(json.dumps(out, separators=(",", ":")) if compact else json.dumps(out, indent=2))
        elif args.action == "path":
            out = shortest_path(graph, args.source, args.target)
            print(json.dumps(out, separators=(",", ":")) if compact else json.dumps(out, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(f"scan-repo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
