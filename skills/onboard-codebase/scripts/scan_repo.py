#!/usr/bin/env python3
"""Build a deterministic, read-only structural and dependency graph for a repository.

Standard-library only. Discovers packages/services, key tooling/config files,
module imports, symbol outlines, Personalized PageRank token-budgeted repo maps,
God Nodes, subsystem clusters, surprising cross-boundary edges, schemas/contracts,
CI vs README command drift, and Git churn hotspots while respecting `.gitignore`
and optional `.agentsignore` without ever reading secret files.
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

if sys.version_info < (3, 9):
    sys.exit("scan_repo.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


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
    ".sql": "sql",
    ".mts": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".scala": "scala",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".dart": "dart",
    ".c": "cpp",
    ".h": "cpp",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".ex": "elixir",
    ".exs": "elixir",
    ".tf": "terraform",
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
    "build.sbt": "scala-sbt",
    "Gemfile": "ruby",
    "composer.json": "php",
    "Package.swift": "swift",
    "pubspec.yaml": "dart-flutter",
    "mix.exs": "elixir",
    "CMakeLists.txt": "cpp-cmake",
    "Chart.yaml": "helm",
    "Pulumi.yaml": "pulumi",
    "dbt_project.yml": "dbt",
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

IMPORTANT_CONFIG_FILES = {
    # Governance, docs, editor
    "AGENTS.md": "agent",
    "DESIGN.md": "design",
    "README.md": "docs",
    "CONTRIBUTING.md": "docs",
    "CHANGELOG.md": "docs",
    "SECURITY.md": "security",
    "CODEOWNERS": "governance",
    ".editorconfig": "editor",
    ".pre-commit-config.yaml": "hooks",
    # Linting, formatting, typechecking
    "tsconfig.json": "typecheck",
    "tsconfig.base.json": "typecheck",
    "jsconfig.json": "typecheck",
    "ruff.toml": "lint",
    ".ruff.toml": "lint",
    "mypy.ini": "typecheck",
    ".mypy.ini": "typecheck",
    "pyrightconfig.json": "typecheck",
    ".flake8": "lint",
    ".pylintrc": "lint",
    "biome.json": "lint",
    "biome.jsonc": "lint",
    "eslint.config.js": "lint",
    "eslint.config.mjs": "lint",
    "eslint.config.cjs": "lint",
    "eslint.config.ts": "lint",
    ".eslintrc": "lint",
    ".eslintrc.json": "lint",
    ".eslintrc.js": "lint",
    ".eslintrc.yml": "lint",
    ".eslintrc.yaml": "lint",
    ".prettierrc": "format",
    ".prettierrc.json": "format",
    ".prettierrc.yml": "format",
    ".prettierrc.yaml": "format",
    ".prettierrc.js": "format",
    ".prettierrc.cjs": "format",
    "prettier.config.js": "format",
    "prettier.config.mjs": "format",
    ".golangci.yml": "lint",
    ".golangci.yaml": "lint",
    "clippy.toml": "lint",
    "rustfmt.toml": "format",
    ".rustfmt.toml": "format",
    ".rubocop.yml": "lint",
    ".clang-format": "format",
    "checkstyle.xml": "lint",
    # Testing
    "jest.config.js": "test",
    "jest.config.ts": "test",
    "jest.config.mjs": "test",
    "jest.config.cjs": "test",
    "vitest.config.ts": "test",
    "vitest.config.js": "test",
    "vitest.config.mts": "test",
    "playwright.config.ts": "test",
    "playwright.config.js": "test",
    "cypress.config.ts": "test",
    "cypress.config.js": "test",
    "pytest.ini": "test",
    "tox.ini": "test",
    "conftest.py": "test",
    "karma.conf.js": "test",
    # Build, bundlers, task runners
    "vite.config.ts": "build",
    "vite.config.js": "build",
    "vite.config.mts": "build",
    "next.config.js": "build",
    "next.config.mjs": "build",
    "next.config.ts": "build",
    "nuxt.config.ts": "build",
    "svelte.config.js": "build",
    "astro.config.mjs": "build",
    "webpack.config.js": "build",
    "rollup.config.js": "build",
    "esbuild.config.js": "build",
    "angular.json": "build",
    "CMakeLists.txt": "build",
    "BUILD": "build",
    "BUILD.bazel": "build",
    "WORKSPACE": "build",
    "justfile": "build",
    "Justfile": "build",
    "Taskfile.yml": "build",
    "Taskfile.yaml": "build",
    "Procfile": "deploy",
    # Cloud / deploy / security / deps
    "vercel.json": "deploy",
    "netlify.toml": "deploy",
    "fly.toml": "deploy",
    "render.yaml": "deploy",
    "railway.json": "deploy",
    "app.yaml": "deploy",
    "samconfig.toml": "deploy",
    "helmfile.yaml": "deploy",
    "skaffold.yaml": "deploy",
    "renovate.json": "deps",
    "dependabot.yml": "deps",
    ".secrets.baseline": "security",
    ".gitleaks.toml": "security",
    ".trivy.yaml": "security",
    # Runtime version pins
    ".nvmrc": "runtime",
    ".node-version": "runtime",
    ".python-version": "runtime",
    ".ruby-version": "runtime",
    ".java-version": "runtime",
    ".tool-versions": "runtime",
    "mise.toml": "runtime",
    "rust-toolchain.toml": "runtime",
}

SCHEMA_EXTS = {".sql", ".proto", ".graphql", ".gql", ".prisma"}
DOC_HOME_CANDIDATES = ("docs", "doc", "adr", "adrs", "rfcs", "architecture", "specs")

# Consume comments and quoted examples as whole tokens before considering import syntax.
JS_IMPORT_RE = re.compile(
    r"""//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`"""
    r"""|\b(?:(?:import|require)\s*\(\s*|import\s+|(?:import|export)\s+[^'";]{1,1500}?\bfrom\s*)"""
    r"""['"](?P<module>[^'"\r\n]+)['"]"""
    r"""|\bimport\s*\(\s*(?P<dynamic>[^'"\s])"""
)
GO_IMPORT_SINGLE_RE = re.compile(r'^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', re.M)
GO_IMPORT_BLOCK_RE = re.compile(r"import\s*\((.*?)\)", re.S)
GO_QUOTED_RE = re.compile(r'"([^"]+)"')
RUST_MOD_RE = re.compile(r"^\s*(?:pub\s+)?(?:mod|use)\s+([A-Za-z0-9_:]+)", re.M)
JAVA_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([A-Za-z0-9_.]+);?", re.M)
CSHARP_USING_RE = re.compile(r"^\s*using\s+(?:static\s+)?([A-Za-z0-9_.]+);", re.M)
RUBY_REQ_RE = re.compile(r"""^\s*require(?:_relative)?\s+['"]([^'"]+)['"]""", re.M)
PHP_USE_RE = re.compile(r"^\s*use\s+([A-Za-z0-9_\\]+);", re.M)
SWIFT_IMPORT_RE = re.compile(r"^\s*(?:@testable\s+)?import\s+(?:(?:class|struct|enum|protocol|func|typealias)\s+)?([A-Za-z0-9_.]+)", re.M)
DART_IMPORT_RE = re.compile(r"""^\s*(?:import|export|part)\s+['"]([^'"]+)['"]""", re.M)
CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.M)
ELIXIR_IMPORT_RE = re.compile(r"^\s*(?:alias|import|use|require)\s+([A-Z][A-Za-z0-9_.]+)", re.M)
TF_MODULE_SOURCE_RE = re.compile(r'module\s+"[^"]+"\s*\{[^{}]*?source\s*=\s*"([^"]+)"', re.S)
JSONC_COMMENT_RE = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
README_CMD_RE = re.compile(
    r"(?:`|^ {0,3})(?:(?:\$\s*)?((?:npm|pnpm|yarn|bun|pytest|python3?|go\s+(?:test|build|run|vet)|cargo\s+(?:test|build|check|clippy|run)|make\s+[a-z0-9_-]+|mvn|gradle|\./gradlew|uv|poetry|swift\s+(?:test|build|run)|flutter\s+(?:test|build|analyze)|dart\s+(?:test|analyze)|mix\s+(?:test|compile)|sbt\s+(?:test|compile)|ctest|terraform\s+(?:plan|validate|test)|dbt\s+(?:test|run))\b[^\n`;&|]{0,80}))",
    re.M,
)
CI_RUN_RE = re.compile(r"^\s*-?\s*run:\s*['\"]?([^\n#'\"]+)['\"]?", re.M)
ENV_KEY_RE = re.compile(r"^\s*([A-Z][A-Z0-9_]{1,63})\s*=", re.M)
TEST_FILE_RE = re.compile(r"(?:^|/)(?:test_[^/]+|[^/]+_test\.[^/]+|[^/]+\.(?:test|spec)\.[^/]+|tests?/.*)$", re.I)

# Symbol-extraction patterns for non-Python languages (pure stdlib)
JS_SYMBOL_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:export\s+(?:default\s+)?)?"
    r"(?:(?:declare|abstract)\s+)?"
    r"(?:(?P<kind>class|interface|type|enum)\s+(?P<name>[A-Za-z_$][A-Za-z0-9_$]*)"
    r"|(?:async\s+)?(?P<fkind>function)\s*\*?\s*(?P<fname>[A-Za-z_$][A-Za-z0-9_$]*)\s*(?P<fargs>\([^)]*\))"
    r"|(?P<vkind>const|let)\s+(?P<vname>[A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:async\s+)?(?P<vargs>\([^)]*\))\s*=>)",
    re.M,
)
GO_SYMBOL_RE = re.compile(
    r"^(?:type\s+(?P<tname>[A-Za-z_][A-Za-z0-9_]*)\s+(?P<tkind>struct|interface)\b"
    r"|func\s+(?:\((?P<recv>[^)]+)\)\s+)?(?P<fname>[A-Za-z_][A-Za-z0-9_]*)\s*(?P<fargs>\([^)]*\))(?P<fret>[^\n{]*))",
    re.M,
)
RUST_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?"
    r"(?:(?P<kind>struct|enum|trait)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<fkind>fn)\s+(?P<fname>[A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*(?P<fargs>\([^)]*\)))",
    re.M,
)
JVM_CS_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?:public|protected|private|internal|static|final|abstract|sealed|data|open|override|async|virtual|partial|suspend)\s+)*"
    r"(?:(?P<kind>class|interface|enum|record|object|struct)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|fun\s+(?P<kname>[A-Za-z_][A-Za-z0-9_]*)\s*(?P<kargs>\([^)]*\)))",
    re.M,
)
RUBY_PHP_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?:public|protected|private|static|abstract|final)\s+)*"
    r"(?:(?P<kind>class|module|interface|trait)\s+(?P<name>[A-Za-z_][A-Za-z0-9_:\\]*)"
    r"|(?:def|function)\s+(?P<fname>[A-Za-z_][A-Za-z0-9_.?!]*)\s*(?P<fargs>\([^)]*\))?)",
    re.M,
)
SWIFT_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?:public|internal|private|fileprivate|open|final|static|class|override|nonisolated)\s+)*"
    r"(?:(?P<kind>class|struct|enum|protocol|actor)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|func\s+(?P<fname>[A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*(?P<fargs>\([^)]*\)))",
    re.M,
)
DART_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?:abstract|sealed|base|interface|final|mixin)\s+)*"
    r"(?:(?P<kind>class|mixin|enum|extension|typedef)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?:Future<[^>]+>|Stream<[^>]+>|void|[A-Z][A-Za-z0-9_<>?]*)\s+(?P<fname>[a-z_][A-Za-z0-9_]*)\s*(?P<fargs>\([^)]*\))\s*(?:async\s*)?(?:\{|=>))",
    re.M,
)
CPP_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?P<kind>class|struct|namespace|enum)\s+(?:class\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_:]*)\s*(?:\{|:)"
    r"|(?:[A-Za-z_][A-Za-z0-9_:<>*&\s]+?)\s+(?P<fname>[A-Za-z_][A-Za-z0-9_:~]*)\s*(?P<fargs>\([^;{}]*\))\s*(?:const\s*)?(?:noexcept\s*)?\{)",
    re.M,
)
ELIXIR_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?P<kind>defmodule|defprotocol|defstruct)\s+(?P<name>[A-Za-z0-9_.]+)"
    r"|(?P<fkind>def|defp|defmacro)\s+(?P<fname>[a-z_][A-Za-z0-9_?!]*)(?P<fargs>\([^)]*\))?)",
    re.M,
)
SCALA_SYMBOL_RE = re.compile(
    r"^[ \t]*(?:(?:sealed|abstract|final|case|private|protected|implicit|override)\s+)*"
    r"(?:(?P<kind>class|trait|object|enum)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|def\s+(?P<fname>[A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\s*(?P<fargs>\([^)]*\))?)",
    re.M,
)
TF_SYMBOL_RE = re.compile(
    r'^(?P<kind>resource|data|module|variable|output)\s+"(?P<n1>[^"]+)"(?:\s+"(?P<n2>[^"]+)")?',
    re.M,
)


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a gitignore-style glob pattern to a compiled regex (pure stdlib)."""
    i = 0
    n = len(pattern)
    out: list[str] = []
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                # '**/' matches zero or more path segments
                if i + 2 < n and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            j = i + 1
            if j < n and pattern[j] in ("!", "^"):
                j += 1
            if j < n and pattern[j] == "]":
                j += 1
            while j < n and pattern[j] != "]":
                j += 1
            if j >= n:
                out.append(re.escape(ch))
                i += 1
            else:
                body = pattern[i + 1:j]
                if body.startswith("!"):
                    body = "^" + body[1:]
                out.append("[" + body + "]")
                i = j + 1
        else:
            out.append(re.escape(ch))
            i += 1
    return re.compile("^" + "".join(out) + "$")


class IgnoreRule:
    __slots__ = ("base_prefix", "negated", "dir_only", "match_path", "regex")

    def __init__(self, base_prefix: str, raw: str) -> None:
        self.base_prefix = base_prefix
        line = raw
        self.negated = False
        if line.startswith("!"):
            self.negated = True
            line = line[1:]
        elif line.startswith(r"\#") or line.startswith(r"\!"):
            line = line[1:]
        self.dir_only = line.endswith("/")
        if self.dir_only:
            line = line[:-1]
        anchored = line.startswith("/")
        if anchored:
            line = line[1:]
        # gitignore: a pattern containing '/' matches relative to the rule file's dir
        self.match_path = anchored or ("/" in line)
        self.regex = _glob_to_regex(line)

    def matches(self, rel_posix: str, is_dir: bool) -> bool:
        if self.dir_only and not is_dir:
            return False
        if self.base_prefix:
            if not rel_posix.startswith(self.base_prefix + "/"):
                return False
            sub = rel_posix[len(self.base_prefix) + 1:]
        else:
            sub = rel_posix
        if not sub:
            return False
        if self.match_path:
            return bool(self.regex.match(sub))
        # Basename match (or any path component when matching a file/dir)
        name = sub.rsplit("/", 1)[-1]
        return bool(self.regex.match(name))


def load_ignore_file(path: Path, base_prefix: str) -> list[IgnoreRule]:
    text = safe_read_text(path, limit_bytes=128_000)
    if not text:
        return []
    rules: list[IgnoreRule] = []
    for raw in text.splitlines():
        line = raw.rstrip("\r\n")
        if not line.strip():
            continue
        if line.lstrip().startswith("#"):
            continue
        # Strip unescaped trailing spaces
        if not line.endswith(r"\ "):
            line = line.rstrip(" ")
        if not line:
            continue
        rules.append(IgnoreRule(base_prefix, line))
    return rules


def is_ignored_by_rules(rel_posix: str, is_dir: bool, rules: list[IgnoreRule]) -> bool:
    ignored = False
    for rule in rules:
        if rule.matches(rel_posix, is_dir):
            ignored = not rule.negated
    return ignored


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


def manifest_kind(path: Path) -> str | None:
    if path.suffix.lower() in {".csproj", ".sln"}:
        return "dotnet"
    return MANIFEST_FILES.get(path.name)


def product_marker(path: Path) -> bool:
    suffix = path.suffix.lower()
    return manifest_kind(path) is not None or suffix in CODE_EXTS or suffix in {".html", ".vue", ".svelte"}


def walk_files(root: Path, scope: str | None = None, max_files: int = 5000, *,
               probe: bool = False) -> tuple[list[Path], list[str], bool, list[str]]:
    base = (root / scope).resolve() if scope else root
    if not base.is_relative_to(root) or not base.is_dir():
        raise ValueError(f"scope must be an existing directory inside the repository: {scope}")
    files: list[Path] = []
    generated_dirs: list[str] = []
    ignore_files: list[str] = []
    truncated = False

    # Load repo-root .agentsignore (optional) and ancestor .gitignore files up to base
    agentsignore_rules: list[IgnoreRule] = []
    agentsignore_path = root / ".agentsignore"
    if agentsignore_path.is_file() and not agentsignore_path.is_symlink():
        agentsignore_rules = load_ignore_file(agentsignore_path, "")
        ignore_files.append(".agentsignore")

    gitignore_by_dir: dict[Path, list[IgnoreRule]] = {}

    def load_dir_gitignore(dpath: Path) -> None:
        if dpath in gitignore_by_dir:
            return
        gi = dpath / ".gitignore"
        if gi.is_file() and not gi.is_symlink():
            prefix = "" if dpath == root else posix_rel(dpath, root)
            gitignore_by_dir[dpath] = load_ignore_file(gi, prefix)
            rel_gi = ".gitignore" if not prefix else f"{prefix}/.gitignore"
            if rel_gi not in ignore_files:
                ignore_files.append(rel_gi)
        else:
            gitignore_by_dir[dpath] = []

    # Pre-load .gitignore along root -> ... -> base
    cur_anc = root
    load_dir_gitignore(cur_anc)
    if base != root:
        for part in base.relative_to(root).parts:
            cur_anc = cur_anc / part
            load_dir_gitignore(cur_anc)

    def active_gitignore_rules(dpath: Path) -> list[IgnoreRule]:
        chain: list[Path] = []
        p = dpath
        while True:
            chain.append(p)
            if p == root or p.parent == p:
                break
            p = p.parent
        chain.reverse()
        merged: list[IgnoreRule] = []
        for anc in chain:
            merged.extend(gitignore_by_dir.get(anc, ()))
        return merged

    def fail_walk(error: OSError) -> None:
        raise error

    for dirpath, dirnames, filenames in os.walk(base, followlinks=False, onerror=fail_walk if probe else None):
        current = Path(dirpath)
        load_dir_gitignore(current)
        gi_rules = active_gitignore_rules(current)

        kept = []
        for d in sorted(dirnames):
            full = current / d
            if full.is_symlink():
                continue
            rel_d = posix_rel(full, root)
            if d in GENERATED_MARKERS:
                generated_dirs.append(rel_d)
            if probe and current == root and d in {"docs", "context", "agents", "playbooks", "workflows"}:
                continue
            if d in SKIP_DIRS:
                continue
            if (gi_rules and is_ignored_by_rules(rel_d, True, gi_rules)) or (
                agentsignore_rules and is_ignored_by_rules(rel_d, True, agentsignore_rules)
            ):
                continue
            kept.append(d)
        dirnames[:] = kept
        for fname in sorted(filenames):
            full = current / fname
            if full.is_symlink() or is_secret_path(full):
                continue
            rel_f = posix_rel(full, root)
            if fname not in {".gitignore", ".agentsignore"} and (
                (gi_rules and is_ignored_by_rules(rel_f, False, gi_rules))
                or (agentsignore_rules and is_ignored_by_rules(rel_f, False, agentsignore_rules))
            ):
                continue
            files.append(full)
            if probe and product_marker(full):
                return files, sorted(set(generated_dirs)), False, sorted(ignore_files)
            if len(files) >= max_files:
                truncated = True
                return files, sorted(set(generated_dirs)), truncated, sorted(ignore_files)
    return files, sorted(set(generated_dirs)), truncated, sorted(ignore_files)


def _trim_sig(sig: str, limit: int = 100) -> str:
    leading = "  " if sig.startswith("  ") else ""
    compact = leading + " ".join(sig.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def _format_py_args(args: ast.arguments) -> str:
    parts: list[str] = []
    for a in args.posonlyargs:
        parts.append(a.arg)
    if args.posonlyargs:
        parts.append("/")
    for a in args.args:
        parts.append(a.arg)
    if args.vararg:
        parts.append("*" + args.vararg.arg)
    elif args.kwonlyargs:
        parts.append("*")
    for a in args.kwonlyargs:
        parts.append(a.arg)
    if args.kwarg:
        parts.append("**" + args.kwarg.arg)
    return "(" + ", ".join(parts) + ")"


def extract_python_symbols(text: str, limit: int = 60) -> list[dict]:
    symbols: list[dict] = []
    consts: list[dict] = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return symbols
    for node in tree.body:
        if len(symbols) >= limit:
            break
        if isinstance(node, ast.ClassDef):
            bases = [ast.unparse(b) for b in node.bases] if hasattr(ast, "unparse") else []
            base_s = f"({', '.join(bases)})" if bases else ""
            symbols.append({
                "kind": "class",
                "name": node.name,
                "sig": _trim_sig(f"class {node.name}{base_s}"),
                "line": node.lineno,
            })
            for item in node.body:
                if len(symbols) >= limit:
                    break
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    prefix = "async def" if isinstance(item, ast.AsyncFunctionDef) else "def"
                    symbols.append({
                        "kind": "method",
                        "name": f"{node.name}.{item.name}",
                        "sig": _trim_sig(f"  {prefix} {item.name}{_format_py_args(item.args)}"),
                        "line": item.lineno,
                    })
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            symbols.append({
                "kind": "func",
                "name": node.name,
                "sig": _trim_sig(f"{prefix} {node.name}{_format_py_args(node.args)}"),
                "line": node.lineno,
            })
        elif isinstance(node, ast.Assign) and len(consts) < 5:
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id.isupper()
                    and len(target.id) >= 3
                    and not target.id.endswith("_RE")
                ):
                    consts.append({
                        "kind": "const",
                        "name": target.id,
                        "sig": _trim_sig(f"const {target.id}"),
                        "line": node.lineno,
                    })
                    if len(consts) >= 5:
                        break
    if consts and len(symbols) < limit:
        symbols.extend(consts[: limit - len(symbols)])
    return symbols


def extract_symbols(text: str, lang: str, limit: int = 60) -> list[dict]:
    if lang == "python":
        return extract_python_symbols(text, limit=limit)
    symbols: list[dict] = []
    if not text:
        return symbols

    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    if lang in {"javascript", "typescript"}:
        for m in JS_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            indent = "  " if len(m.group("indent") or "") >= 2 else ""
            if m.group("kind"):
                kind = "class" if m.group("kind") == "class" else "type"
                name = m.group("name")
                sig = f"{indent}{m.group('kind')} {name}"
            elif m.group("fkind"):
                kind = "func"
                name = m.group("fname")
                sig = f"{indent}function {name}{m.group('fargs')}"
            else:
                kind = "func"
                name = m.group("vname")
                sig = f"{indent}{m.group('vkind')} {name}{m.group('vargs')} =>"
            symbols.append({"kind": kind, "name": name, "sig": _trim_sig(sig), "line": line_of(m.start())})
    elif lang == "go":
        for m in GO_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("tname"):
                symbols.append({
                    "kind": "type",
                    "name": m.group("tname"),
                    "sig": _trim_sig(f"type {m.group('tname')} {m.group('tkind')}"),
                    "line": line_of(m.start()),
                })
            else:
                recv = f"({m.group('recv').strip()}) " if m.group("recv") else ""
                ret = f" {m.group('fret').strip()}" if (m.group("fret") or "").strip() else ""
                symbols.append({
                    "kind": "method" if recv else "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"func {recv}{m.group('fname')}{m.group('fargs')}{ret}"),
                    "line": line_of(m.start()),
                })
    elif lang == "rust":
        for m in RUST_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"fn {m.group('fname')}{m.group('fargs')}"),
                    "line": line_of(m.start()),
                })
    elif lang in {"java", "kotlin", "csharp"}:
        for m in JVM_CS_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class" if m.group("kind") in {"class", "struct", "object"} else "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                symbols.append({
                    "kind": "func",
                    "name": m.group("kname"),
                    "sig": _trim_sig(f"fun {m.group('kname')}{m.group('kargs')}"),
                    "line": line_of(m.start()),
                })
    elif lang in {"ruby", "php"}:
        for m in RUBY_PHP_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                args = m.group("fargs") or ""
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"def {m.group('fname')}{args}"),
                    "line": line_of(m.start()),
                })
    elif lang == "swift":
        for m in SWIFT_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class" if m.group("kind") in {"class", "struct", "actor"} else "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"func {m.group('fname')}{m.group('fargs')}"),
                    "line": line_of(m.start()),
                })
    elif lang == "dart":
        for m in DART_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class" if m.group("kind") in {"class", "mixin"} else "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"{m.group('fname')}{m.group('fargs')}"),
                    "line": line_of(m.start()),
                })
    elif lang == "cpp":
        for m in CPP_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class" if m.group("kind") in {"class", "struct"} else "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            elif m.group("fname") not in {"if", "for", "while", "switch", "catch"}:
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"{m.group('fname')}{m.group('fargs')}"),
                    "line": line_of(m.start()),
                })
    elif lang == "elixir":
        for m in ELIXIR_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                args = m.group("fargs") or ""
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"{m.group('fkind')} {m.group('fname')}{args}"),
                    "line": line_of(m.start()),
                })
    elif lang == "scala":
        for m in SCALA_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            if m.group("kind"):
                symbols.append({
                    "kind": "class" if m.group("kind") in {"class", "object"} else "type",
                    "name": m.group("name"),
                    "sig": _trim_sig(f"{m.group('kind')} {m.group('name')}"),
                    "line": line_of(m.start()),
                })
            else:
                args = m.group("fargs") or ""
                symbols.append({
                    "kind": "func",
                    "name": m.group("fname"),
                    "sig": _trim_sig(f"def {m.group('fname')}{args}"),
                    "line": line_of(m.start()),
                })
    elif lang == "terraform":
        for m in TF_SYMBOL_RE.finditer(text):
            if len(symbols) >= limit:
                break
            n2 = f".{m.group('n2')}" if m.group("n2") else ""
            name = f"{m.group('n1')}{n2}"
            symbols.append({
                "kind": m.group("kind"),
                "name": name,
                "sig": _trim_sig(f"{m.group('kind')} {name}"),
                "line": line_of(m.start()),
            })
    return symbols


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
            if match["module"]:
                out.append((match["module"], "EXTRACTED"))
            elif match["dynamic"]:
                out.append(("<computed import>", "UNKNOWN"))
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
    elif lang == "scala":
        for match in JAVA_IMPORT_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "swift":
        for match in SWIFT_IMPORT_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "dart":
        for match in DART_IMPORT_RE.finditer(text):
            raw = match.group(1)
            if not raw.startswith("dart:"):
                out.append((raw, "EXTRACTED"))
    elif lang == "cpp":
        for match in CPP_INCLUDE_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "elixir":
        for match in ELIXIR_IMPORT_RE.finditer(text):
            out.append((match.group(1), "EXTRACTED"))
    elif lang == "terraform":
        for match in TF_MODULE_SOURCE_RE.finditer(text):
            src = match.group(1)
            if src.startswith(("./", "../")):
                out.append((src, "EXTRACTED"))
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


def load_workspace_packages(root: Path, files: list[Path], exact: dict[str, str]) -> dict[str, tuple[str | None, str]]:
    """Map JS/TS workspace package names (e.g. @org/pkg) to (entry_rel, base_dir_prefix)."""
    pkgs: dict[str, tuple[str | None, str]] = {}
    for path in files:
        if path.name != "package.json":
            continue
        text = safe_read_text(path)
        if not text:
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        pkg_dir = PurePosixPath(posix_rel(path, root)).parent
        dir_prefix = "" if pkg_dir.as_posix() == "." else pkg_dir.as_posix()
        candidates: list[str] = []
        for field in ("source", "main", "module", "types"):
            val = data.get(field)
            if isinstance(val, str) and val.strip():
                cleaned = val.lstrip("./")
                candidates.append(f"{dir_prefix}/{cleaned}" if dir_prefix else cleaned)
                candidates.append(re.sub(r"\.(?:js|mjs|cjs|d\.ts)$", "", candidates[-1]))
        exports = data.get("exports")
        if isinstance(exports, str):
            cleaned = exports.lstrip("./")
            candidates.append(f"{dir_prefix}/{cleaned}" if dir_prefix else cleaned)
        elif isinstance(exports, dict):
            dot = exports.get(".")
            if isinstance(dot, str):
                cleaned = dot.lstrip("./")
                candidates.append(f"{dir_prefix}/{cleaned}" if dir_prefix else cleaned)
            elif isinstance(dot, dict):
                for subk in ("import", "default", "types", "require"):
                    sv = dot.get(subk)
                    if isinstance(sv, str):
                        cleaned = sv.lstrip("./")
                        candidates.append(f"{dir_prefix}/{cleaned}" if dir_prefix else cleaned)
        for fallback in ("src/index", "index", "src"):
            candidates.append(f"{dir_prefix}/{fallback}" if dir_prefix else fallback)
        entry_rel = next((exact[c] for c in candidates if c in exact), None)
        sub_prefix = f"{dir_prefix}/src" if dir_prefix and any(k.startswith(f"{dir_prefix}/src/") for k in exact) else dir_prefix
        if entry_rel or dir_prefix:
            pkgs[name.strip()] = (entry_rel, sub_prefix)
    return pkgs


def sanitize_url_no_creds(raw: str) -> str:
    """Strip any user:pass@ credentials from a URL before surfacing it."""
    return re.sub(r"(https?://)[^/\s@]+@", r"\1", raw.strip().strip("'\""))


def extract_resource_clues(root: Path, files: list[Path]) -> dict:
    """Extract strictly non-secret clues to pre-fill context/resources.yaml."""
    mcp_servers: list[dict] = []
    compose_services: list[dict] = []
    api_specs: list[str] = []
    design_assets: list[str] = []
    seed_scripts: list[str] = []
    package_registries: list[dict] = []
    stack_versions: list[dict] = []

    tracked_frameworks = (
        "@angular/core", "react", "next", "vue", "nuxt", "svelte", "astro",
        "@tanstack/react-start", "@tanstack/react-router", "@remix-run/react",
        "@nestjs/core", "express", "fastify", "hono",
        "drizzle-orm", "prisma", "@prisma/client", "better-auth", "next-auth",
        "tailwindcss", "vitest", "playwright", "@playwright/test",
        "typescript", "vite",
    )

    # 1. MCP server names ONLY (never env/headers/args/secrets)
    mcp_candidates = [root / ".mcp.json", root / "mcp.json", root / ".cursor/mcp.json"]
    for cand in mcp_candidates:
        if not cand.is_file() or cand.is_symlink():
            continue
        text = safe_read_text(cand)
        if not text:
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        servers = data.get("mcpServers") or data.get("servers")
        if isinstance(servers, dict):
            rel = posix_rel(cand, root)
            for sname in sorted(servers):
                if isinstance(sname, str) and sname.strip():
                    mcp_servers.append({"name": sname.strip(), "source": rel, "confidence": "EXTRACTED"})

    # 1b. Non-secret private registry URLs from dotfiles/configs (strip auth tokens/passwords)
    for cfg_name, eco in (
        (".npmrc", "npm"), (".yarnrc.yml", "npm"),
        ("pip.conf", "pypi"), ("uv.toml", "pypi"),
    ):
        cfg = root / cfg_name
        if not cfg.is_file() or cfg.is_symlink():
            continue
        text = safe_read_text(cfg) or ""
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "_auth" in s.lower() or "token" in s.lower() or "password" in s.lower():
                continue
            m_reg = re.match(r"^(?:(@[a-z0-9._-]+):)?(?:registry|npmRegistryServer|index-url|extra-index-url)\s*[:=]\s*(https?://\S+)", s, re.I)
            if m_reg:
                url = sanitize_url_no_creds(m_reg.group(2))
                scope = m_reg.group(1) or "default"
                package_registries.append({
                    "ecosystem": eco,
                    "scope": scope,
                    "url": url,
                    "source": cfg_name,
                    "confidence": "EXTRACTED",
                })

    # 1c. Runtime pin dotfiles (.nvmrc, .node-version, .python-version, .java-version)
    for pin_file, comp in (
        (".nvmrc", "node"), (".node-version", "node"),
        (".python-version", "python"), (".java-version", "java"),
    ):
        pf = root / pin_file
        if pf.is_file() and not pf.is_symlink():
            val = (safe_read_text(pf) or "").strip().splitlines()
            if val and val[0].strip():
                stack_versions.append({
                    "component": comp,
                    "version": val[0].strip()[:40],
                    "source": pin_file,
                    "confidence": "EXTRACTED",
                })

    # 2. Compose service names + images ONLY (never environment values)
    for path in files:
        rel = posix_rel(path, root)
        low = path.name.lower()
        if low in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}:
            text = safe_read_text(path) or ""
            in_services = False
            cur_svc: str | None = None
            svc_image: dict[str, str] = {}
            for line in text.splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                indent = len(line) - len(line.lstrip(" "))
                if indent == 0:
                    in_services = line.strip() == "services:"
                    cur_svc = None
                    continue
                if not in_services:
                    continue
                if indent == 2 and line.strip().endswith(":"):
                    cur_svc = line.strip()[:-1].strip()
                    svc_image.setdefault(cur_svc, "")
                elif cur_svc and indent >= 4:
                    m_img = re.match(r"^\s+image:\s*['\"]?([^'\"#\s]+)", line)
                    if m_img:
                        svc_image[cur_svc] = m_img.group(1)
            for sname, img in sorted(svc_image.items()):
                compose_services.append({
                    "service": sname,
                    "image": img or "build",
                    "source": rel,
                    "confidence": "EXTRACTED",
                })

        # 3. API & contract specs (OpenAPI, Swagger, AsyncAPI, Postman, Bruno)
        if (
            re.search(r"(?:openapi|swagger|asyncapi|postman_collection)", low)
            and path.suffix.lower() in {".yml", ".yaml", ".json"}
        ) or low == "bruno.json":
            api_specs.append(rel)

        # 4. Design systems / Storybook / tokens
        if ".storybook" in PurePosixPath(rel).parts or re.search(r"(?:^|[-_.])(?:design-?tokens|tokens)\.(?:json|css|ts)$", low):
            design_assets.append(rel)

        # 5. Seed scripts & pinned versions from manifests
        if "seed" in low and path.suffix.lower() in {".py", ".ts", ".js", ".mjs", ".sh", ".sql"}:
            seed_scripts.append(rel)
        if low == "package.json":
            text = safe_read_text(path) or ""
            try:
                pdata = json.loads(text)
            except json.JSONDecodeError:
                pdata = None
            if isinstance(pdata, dict):
                if isinstance(pdata.get("scripts"), dict):
                    for sk in sorted(pdata["scripts"]):
                        if "seed" in str(sk).lower():
                            seed_scripts.append(f"{rel}#scripts.{sk}")
                if isinstance(pdata.get("engines"), dict):
                    for eng, ver in sorted(pdata["engines"].items()):
                        if isinstance(ver, str) and ver.strip():
                            stack_versions.append({
                                "component": eng,
                                "version": ver.strip()[:40],
                                "source": rel,
                                "confidence": "EXTRACTED",
                            })
                merged_deps = {}
                for dkey in ("dependencies", "devDependencies"):
                    if isinstance(pdata.get(dkey), dict):
                        merged_deps.update(pdata[dkey])
                for fw in tracked_frameworks:
                    if fw in merged_deps and isinstance(merged_deps[fw], str):
                        stack_versions.append({
                            "component": fw,
                            "version": merged_deps[fw].strip()[:40],
                            "source": rel,
                            "confidence": "EXTRACTED",
                        })
        elif low == "pyproject.toml":
            text = safe_read_text(path) or ""
            m_py = re.search(r'requires-python\s*=\s*["\']([^"\']+)["\']', text)
            if m_py:
                stack_versions.append({
                    "component": "python",
                    "version": m_py.group(1).strip()[:40],
                    "source": rel,
                    "confidence": "EXTRACTED",
                })
        elif low == "go.mod":
            text = safe_read_text(path) or ""
            m_go = re.search(r"^go\s+([0-9]+\.[0-9]+(?:\.[0-9]+)?)", text, re.M)
            if m_go:
                stack_versions.append({
                    "component": "go",
                    "version": m_go.group(1),
                    "source": rel,
                    "confidence": "EXTRACTED",
                })
        elif low in {"pom.xml", "build.gradle", "build.gradle.kts"}:
            text = safe_read_text(path) or ""
            m_java = re.search(r"(?:<java\.version>|sourceCompatibility\s*=\s*['\"]?|jvmToolchain\()\s*([0-9.]+)", text)
            if m_java:
                stack_versions.append({
                    "component": "java",
                    "version": m_java.group(1),
                    "source": rel,
                    "confidence": "EXTRACTED",
                })

    # Deduplicate stack_versions preserving order
    seen_sv: set[tuple[str, str, str]] = set()
    dedup_sv: list[dict] = []
    for item in stack_versions:
        key = (item["component"], item["version"], item["source"])
        if key not in seen_sv:
            seen_sv.add(key)
            dedup_sv.append(item)

    return {
        "mcp_servers": mcp_servers[:20],
        "package_registries": package_registries[:15],
        "stack_versions": dedup_sv[:25],
        "compose_services": compose_services[:20],
        "api_specs": sorted(set(api_specs))[:20],
        "design_assets": sorted(set(design_assets))[:20],
        "seed_scripts": sorted(set(seed_scripts))[:20],
    }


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
        if p.stem in {"__init__", "index", "mod"} or (p.suffix == ".tf" and p.stem == "main"):
            parent_posix = p.parent.as_posix()
            if parent_posix != ".":
                exact[parent_posix] = rel
                exact[parent_posix.replace("/", ".")] = rel
        parts = p.parts
        # Strip leading src/ or lib/ or Maven/Gradle/SBT/Swift prefixes
        for marker in (
            ("src", "main", "kotlin"), ("src", "main", "java"), ("src", "main", "scala"),
            ("src", "test", "kotlin"), ("src", "test", "java"), ("src", "test", "scala"),
            ("Sources",), ("include",),
        ):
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
                   ts_aliases: list[tuple[str, str, str]] | None = None,
                   workspace_pkgs: dict[str, tuple[str | None, str]] | None = None) -> tuple[str | None, str]:
    src_parent = PurePosixPath(source_rel).parent
    if lang in {"javascript", "typescript"} and not raw.startswith("."):
        if workspace_pkgs:
            if raw in workspace_pkgs and workspace_pkgs[raw][0]:
                return workspace_pkgs[raw][0], "EXTRACTED"
            for pkg_name, (_, sub_prefix) in workspace_pkgs.items():
                if raw.startswith(pkg_name + "/") and sub_prefix:
                    sub = raw[len(pkg_name) + 1:]
                    mapped = f"{sub_prefix}/{sub}"
                    stripped = re.sub(r"\.(?:js|mjs|cjs|ts|tsx|jsx)$", "", mapped)
                    if mapped in exact:
                        return exact[mapped], "EXTRACTED"
                    if stripped in exact:
                        return exact[stripped], "EXTRACTED"
        if ts_aliases:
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
    if lang == "dart" and raw.startswith("package:"):
        after_pkg = raw[len("package:"):].split("/", 1)
        if len(after_pkg) == 2:
            for cand in (after_pkg[1], f"lib/{after_pkg[1]}", re.sub(r"\.dart$", "", after_pkg[1])):
                if cand in exact:
                    return exact[cand], "EXTRACTED"
    if (lang in {"javascript", "typescript", "dart", "cpp", "terraform"} and raw.startswith(".")) or (
        lang in {"dart", "cpp"} and "/" in raw and not raw.startswith("package:")
    ):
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
        stripped = re.sub(r"\.(?:js|mjs|cjs|ts|tsx|jsx|dart)$", "", candidate)
        if stripped in exact:
            return exact[stripped], "EXTRACTED"
        if lang in {"javascript", "typescript", "terraform"}:
            return None, "EXTRACTED"
    if lang == "elixir" and "." in raw:
        snake_segs = [re.sub(r"(?<!^)([A-Z])", r"_\1", seg).lower() for seg in raw.split(".")]
        for start in range(len(snake_segs)):
            cand = "/".join(snake_segs[start:])
            if cand in exact:
                return exact[cand], "EXTRACTED"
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
    important_configs: list[dict] = []

    for path in files:
        rel = posix_rel(path, root)
        name = path.name
        parts = PurePosixPath(rel).parts

        if parts and parts[0].lower() in DOC_HOME_CANDIDATES and parts[0] not in doc_homes:
            doc_homes.append(parts[0])
        if name == "GRAPH_REPORT.md":
            graphify_reports.append(rel)

        cfg_cat = IMPORTANT_CONFIG_FILES.get(name)
        if cfg_cat and (len(parts) <= 3 or rel in {".github/CODEOWNERS", ".github/dependabot.yml"}):
            important_configs.append({
                "path": rel,
                "category": cfg_cat,
                "confidence": "EXTRACTED",
            })

        kind = manifest_kind(path)
        if kind is not None:
            pkg_dir = PurePosixPath(rel).parent.as_posix()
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

    important_configs.sort(key=lambda item: (item["path"].count("/"), item["category"], item["path"]))

    return {
        "packages": packages,
        "important_configs": important_configs[:60],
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
        res = subprocess.run(args, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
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


def resource_links(rel, text):
    """Literal endpoint and SQL relationships are hints, never verification evidence."""
    provides, uses = set(), set()
    path = PurePosixPath(rel)
    if path.stem in {"page", "route", "layout"} and "app" in path.parts:
        parts = path.parts[path.parts.index("app")+1:-1]
        if path.stem == "route":
            provides.add("url:/" + "/".join(parts))
        elif path.stem == "layout":
            provides.add("layout:" + str(path.parent))
        else:
            for parent in path.parents:
                uses.add("layout:" + str(parent))
    if path.suffix in {".js", ".ts", ".tsx", ".jsx", ".py"}:
        provides.update("url:" + url for url in re.findall(
            r"""\b(?:app|router|server)\.(?:route|get|post|put|delete|patch)\(\s*['"](/[\w/-]*)['"]""", text))
        uses.update("url:" + url for url in re.findall(
            r"""\b(?:fetch|(?:axios|requests|client)\.(?:get|post|put|patch|delete))\(\s*['"](/[\w/-]*)['"]""", text))
    if path.suffix == ".sql":
        provides.update("table:" + name.lower() for name in re.findall(
            r"(?i)\bcreate\s+table\s+(?:if\s+not\s+exists\s+)?([\w.]+)", text))
    uses.update("table:" + name.lower() for name in re.findall(
        r"(?i)\b(?:select\s+[^;\n]{1,200}?\s+from|insert\s+into|alter\s+table|delete\s+from|references|join|update)\s+([\w.]+)", text))
    return sorted(provides), sorted(uses)


def scan_repository(root: Path, scope: str | None = None, cache_path: Path | None = None,
                    write_cache: bool = False, include_symbols: bool = False) -> dict:
    cached_files: dict[str, dict] = {}
    if cache_path and cache_path.is_file() and not cache_path.is_symlink():
        try:
            prev = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(prev, dict) and prev.get("parser") == 2 and isinstance(prev.get("file_index"), dict):
                cached_files = prev["file_index"]
        except (OSError, json.JSONDecodeError):
            cached_files = {}

    files, generated_dirs, truncated, ignore_files = walk_files(root, scope)
    languages: Counter[str] = Counter()
    code_files: list[tuple[Path, str, str]] = []
    test_areas: Counter[str] = Counter()
    code_areas: Counter[str] = Counter()
    file_index: dict[str, dict] = {}
    file_symbols: dict[str, list[dict]] = {}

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
    workspace_pkgs = load_workspace_packages(root, files, exact)

    edges: list[dict] = []
    external_imports: Counter[str] = Counter()
    seen_edges: set[tuple[str, str]] = set()
    cache_hits = 0
    providers = defaultdict(set)
    consumers = defaultdict(set)
    unresolved = []
    boundaries = {}

    for path, rel, lang in code_files:
        sha = file_digest(path)
        prev_entry = cached_files.get(rel)
        text: str | None = None
        if prev_entry and prev_entry.get("sha256") == sha and isinstance(prev_entry.get("raw_imports"), list):
            raw_imports = [(item[0], item[1]) for item in prev_entry["raw_imports"]]
            provides, uses = prev_entry["links"]
            boundary = prev_entry.get("boundary")
            cache_hits += 1
        else:
            text = safe_read_text(path) or ""
            provides, uses = resource_links(rel, text)
            directive = re.match(r"""^\s*['"]use (client|server)['"]""", text)
            boundary = directive[1] if directive else None
            raw_imports = (
                extract_python_imports(text, rel)
                if lang == "python"
                else extract_regex_imports(text, lang, rel)
            )
        cached_syms = prev_entry.get("symbols") if (prev_entry and prev_entry.get("sha256") == sha) else None
        syms: list[dict] | None = None
        if include_symbols or write_cache:
            if isinstance(cached_syms, list):
                syms = cached_syms
            else:
                if text is None:
                    text = safe_read_text(path) or ""
                syms = extract_symbols(text, lang)
            if include_symbols:
                file_symbols[rel] = syms
        entry_data: dict = {"sha256": sha, "lang": lang, "raw_imports": [[r, c] for r, c in raw_imports]}
        if syms is not None:
            entry_data["symbols"] = syms
        entry_data["links"] = [provides, uses]
        entry_data["boundary"] = boundary
        if boundary:
            boundaries[rel] = boundary
        for resource in provides:
            providers[resource].add(rel)
        for resource in uses:
            consumers[resource].add(rel)
        file_index[rel] = entry_data
        for raw, conf in raw_imports:
            target, resolved_conf = resolve_import(rel, raw, lang, exact, by_stem, ts_aliases, workspace_pkgs)
            if target and target != rel:
                if (rel, target) not in seen_edges:
                    seen_edges.add((rel, target))
                    edges.append({
                        "from": rel,
                        "to": target,
                        "relation": "imports",
                        "confidence": resolved_conf if conf == "EXTRACTED" else conf,
                    })
            elif not target and (raw.startswith(".") or conf == "UNKNOWN"):
                unresolved.append({"from": rel, "confidence": "UNKNOWN", "relation": "imports"})
            elif not raw.startswith("."):
                top_pkg = raw.split("/")[0].split(".")[0].split("::")[0]
                if top_pkg:
                    external_imports[top_pkg] += 1

    for resource in sorted(providers.keys() & consumers.keys()):
        if len(providers[resource]) > 1:
            unresolved.append({"relation": resource.partition(":")[0], "confidence": "UNKNOWN"})
            continue
        target = next(iter(providers[resource]))
        for rel in sorted(consumers[resource] - {target}):
            if (rel, target) not in seen_edges:
                edges.append({"from": rel, "to": target, "relation": resource.partition(":")[0],
                              "confidence": "INFERRED"})
                seen_edges.add((rel, target))
    in_deg: Counter[str] = Counter()
    out_deg: Counter[str] = Counter()
    surprising: list[dict] = []
    area_edges: Counter[tuple[str, str]] = Counter()
    tested_target_areas: set[str] = set()
    test_root_names = {"test", "tests", "__tests__", "spec", "specs", "e2e"}
    shared_util_names = {"lib", "utils", "shared", "common", "types"}
    for e in edges:
        out_deg[e["from"]] += 1
        in_deg[e["to"]] += 1
        a_from, a_to = area_key(e["from"]), area_key(e["to"])
        from_is_test = bool(TEST_FILE_RE.search(e["from"])) or (a_from.split("/")[0].lower() in test_root_names)
        if from_is_test:
            tested_target_areas.add(a_to)
        if a_from != a_to:
            area_edges[(a_from, a_to)] += 1
            to_leaf = a_to.rsplit("/", 1)[-1].lower()
            if not from_is_test and to_leaf not in shared_util_names:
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

    untested_areas = sorted(
        a for a, cnt in code_areas.items()
        if cnt >= 2
        and test_areas[a] == 0
        and a not in tested_target_areas
        and a != "docs"
        and not a.startswith("docs/")
    )
    clusters = detect_clusters(code_rels, edges)
    meta = parse_manifests_and_ci(root, files)
    resource_clues = extract_resource_clues(root, files)
    hotspots = git_hotspots(root, scope)

    # Sort surprising edges: prefer rare cross-area bridges (lowest area_edges count = most surprising)
    surprising.sort(key=lambda s: (area_edges[(s["from_area"], s["to_area"])], s["from"], s["to"]))

    report = {
        "root": root.name,
        "scope": scope or ".",
        "truncated": truncated,
        "unresolved": unresolved[:50],
        "runtime_directives": boundaries,
        "summary": {
            "files_scanned": len(files),
            "code_files": len(code_files),
            "internal_edges": len(edges),
            "unknown_links": len(unresolved),
            "languages": dict(languages.most_common()),
            "cache_hits": cache_hits,
            "areas": sorted(set(code_areas) | set(test_areas)),
            "ignore_files": ignore_files,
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
        "resource_clues": resource_clues,
        **meta,
        "nodes": code_rels,
        "edges": edges,
        "top_external_imports": dict(external_imports.most_common(20)),
    }
    if include_symbols:
        report["file_symbols"] = file_symbols

    if write_cache and cache_path:
        resolved_cache = cache_path.resolve()
        if not resolved_cache.is_relative_to(root):
            raise ValueError("cache path must stay inside the repository")
        resolved_cache.parent.mkdir(parents=True, exist_ok=True)
        resolved_cache.write_text(
            json.dumps({"parser": 2, "scope": scope or ".", "file_index": file_index}, indent=2) + "\n",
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
        q = deque([(target, 0, "EXTRACTED")])
        found = []
        while q:
            cur, depth, prior = q.popleft()
            if depth >= hops:
                continue
            for nxt, conf in sorted(adj.get(cur, [])):
                if nxt not in seen:
                    seen.add(nxt)
                    if prior == "INFERRED":
                        conf = prior
                    found.append({"node": nxt, "hop": depth + 1, "area": area_key(nxt), "confidence": conf})
                    q.append((nxt, depth + 1, conf))
        return found

    callers = bfs(rev)
    deps = bfs(fwd)
    god_set = {g["node"] for g in graph["god_nodes"][:5]}
    return {
        "target": target,
        "area": area_key(target),
        "is_god_node": target in god_set,
        "truncated": graph["truncated"],
        "unknown_links": graph["summary"]["unknown_links"],
        "unresolved": graph["unresolved"],
        "runtime_directives": {n: graph["runtime_directives"][n] for n in
                               [target] + [v["node"] for v in callers + deps] if n in graph["runtime_directives"]},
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


def _estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


def resolve_focus_nodes(nodes: list[str], focus_args: list[str]) -> list[str]:
    if not focus_args:
        return []
    node_set = set(nodes)
    resolved: list[str] = []
    seen: set[str] = set()
    for raw in focus_args:
        norm = raw.replace("\\", "/").lstrip("./").rstrip("/")
        if not norm:
            continue
        matched: list[str] = []
        if norm in node_set:
            matched = [norm]
        else:
            # Directory prefix match or unique path-suffix match
            dir_matches = [n for n in nodes if n.startswith(norm + "/")]
            if dir_matches:
                matched = dir_matches
            else:
                suf_matches = [n for n in nodes if n.endswith("/" + norm) or n.endswith(norm)]
                if len(suf_matches) == 1:
                    matched = suf_matches
                elif suf_matches:
                    matched = suf_matches
        for m in matched:
            if m not in seen:
                seen.add(m)
                resolved.append(m)
    if not resolved:
        raise ValueError(f"no scanned code files matched --focus: {', '.join(focus_args)}")
    return resolved


def compute_pagerank(nodes: list[str], edges: list[dict], focus_nodes: list[str] | None = None,
                     damping: float = 0.85, iterations: int = 25) -> dict[str, float]:
    """Pure-stdlib Personalized PageRank over the internal import graph."""
    if not nodes:
        return {}
    node_set = set(nodes)
    focus_set = set(focus_nodes or []) & node_set

    # Build weighted directed graph: forward import (1.0) + reverse caller edge (0.35)
    out_weights: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    out_sum: dict[str, float] = {n: 0.0 for n in nodes}
    for e in edges:
        u, v = e["from"], e["to"]
        if u in node_set and v in node_set and u != v:
            out_weights[u].append((v, 1.0))
            out_sum[u] += 1.0
            out_weights[v].append((u, 0.35))
            out_sum[v] += 0.35

    # Personalization vector: 80% mass on focus files when provided; else de-prioritize tests
    pers: dict[str, float] = {}
    if focus_set:
        others = [n for n in nodes if n not in focus_set]
        if others:
            f_mass = 0.80 / len(focus_set)
            other_raw = {n: (0.35 if TEST_FILE_RE.search(n) else 1.0) for n in others}
            other_total = sum(other_raw.values())
            for n in nodes:
                pers[n] = f_mass if n in focus_set else (0.20 * other_raw[n] / other_total)
        else:
            f_mass = 1.0 / len(focus_set)
            for n in nodes:
                pers[n] = f_mass
    else:
        raw_p = {n: (0.25 if TEST_FILE_RE.search(n) else 1.0) for n in nodes}
        total_p = sum(raw_p.values())
        for n in nodes:
            pers[n] = raw_p[n] / total_p

    ranks = dict(pers)
    for _ in range(iterations):
        dangling_mass = sum(ranks[n] for n in nodes if out_sum[n] == 0.0)
        new_ranks = {n: (1.0 - damping + damping * dangling_mass) * pers[n] for n in nodes}
        for u in nodes:
            denom = out_sum[u]
            if denom > 0.0:
                share = damping * ranks[u] / denom
                for v, w in out_weights[u]:
                    new_ranks[v] += share * w
        ranks = new_ranks
    return ranks


def build_repo_map(graph: dict, focus_args: list[str] | None = None, budget_tokens: int = 2048) -> dict:
    if budget_tokens < 128:
        raise ValueError("--budget must be at least 128 tokens")
    nodes = sorted(graph.get("nodes") or [])
    edges = graph.get("edges") or []
    file_symbols = graph.get("file_symbols") or {}
    focus_nodes = resolve_focus_nodes(nodes, focus_args or [])
    focus_set = set(focus_nodes)

    in_deg: Counter[str] = Counter()
    out_deg: Counter[str] = Counter()
    for e in edges:
        out_deg[e["from"]] += 1
        in_deg[e["to"]] += 1

    ranks = compute_pagerank(nodes, edges, focus_nodes=focus_nodes)
    ranked_nodes = sorted(nodes, key=lambda n: (-round(ranks.get(n, 0.0), 8), n))

    # Reserve ~55 tokens for header + optional top config summary line
    top_configs = [c["path"] for c in (graph.get("important_configs") or []) if "/" not in c["path"]][:10]
    used_tokens = 40 + (_estimate_tokens("Config: " + ", ".join(top_configs)) if top_configs else 0)
    entries: list[dict] = []
    omitted_files = 0

    # Cap tokens per individual file when multiple files exist so one large file
    # cannot starve the rest of the PageRank neighborhood.
    per_file_cap = max(80, min(420, budget_tokens // 3)) if len(ranked_nodes) > 1 else budget_tokens

    for idx, node in enumerate(ranked_nodes):
        score = round(ranks.get(node, 0.0), 4)
        is_focus = node in focus_set
        tag = " [focus]" if is_focus else ""
        header = f"{node}{tag} (rank={score:.4f}, in={in_deg[node]}, out={out_deg[node]})"
        header_tok = _estimate_tokens(header)
        if idx > 0 and used_tokens + header_tok > budget_tokens:
            omitted_files = len(ranked_nodes) - idx
            break
        used_tokens += header_tok
        file_tok = header_tok

        all_syms = file_symbols.get(node) or []
        shown_syms: list[dict] = []
        skipped_syms = 0
        for s_idx, sym in enumerate(all_syms):
            line_text = f"  L{sym['line']}: {sym['sig']}"
            sym_tok = _estimate_tokens(line_text)
            if used_tokens + sym_tok > budget_tokens or (shown_syms and file_tok + sym_tok > per_file_cap):
                skipped_syms = len(all_syms) - s_idx
                break
            shown_syms.append(sym)
            used_tokens += sym_tok
            file_tok += sym_tok

        entries.append({
            "path": node,
            "focus": is_focus,
            "rank": score,
            "in_degree": in_deg[node],
            "out_degree": out_deg[node],
            "symbols": shown_syms,
            "omitted_symbols": skipped_syms,
        })

    return {
        "root": graph["root"],
        "scope": graph["scope"],
        "focus": focus_nodes,
        "budget_tokens": budget_tokens,
        "estimated_tokens": used_tokens,
        "total_code_files": len(nodes),
        "shown_files": len(entries),
        "omitted_files": omitted_files,
        "important_configs": top_configs,
        "files": entries,
    }


def render_repo_map_text(repo_map: dict) -> str:
    focus_str = ", ".join(repo_map["focus"][:4])
    if len(repo_map["focus"]) > 4:
        focus_str += f" (+{len(repo_map['focus']) - 4} more)"
    if not focus_str:
        focus_str = "global"
    lines = [
        (
            f"# Repo map: {repo_map['root']} "
            f"(scope: {repo_map['scope']}, focus: {focus_str}, "
            f"~{repo_map['estimated_tokens']}/{repo_map['budget_tokens']} tokens, "
            f"{repo_map['shown_files']}/{repo_map['total_code_files']} code files)"
        ),
    ]
    if repo_map["important_configs"]:
        lines.append("Config: " + ", ".join(repo_map["important_configs"]))
    lines.append("")
    if not repo_map["files"]:
        lines.append("(no code files found in scope)")
        return "\n".join(lines) + "\n"
    for entry in repo_map["files"]:
        tag = " [focus]" if entry["focus"] else ""
        lines.append(
            f"{entry['path']}{tag} (rank={entry['rank']:.4f}, in={entry['in_degree']}, out={entry['out_degree']})"
        )
        for sym in entry["symbols"]:
            lines.append(f"  L{sym['line']}: {sym['sig']}")
        if entry["omitted_symbols"]:
            lines.append(f"  ... (+{entry['omitted_symbols']} more symbols)")
    if repo_map["omitted_files"]:
        lines.append(f"\n... (+{repo_map['omitted_files']} lower-ranked files omitted to stay within --budget {repo_map['budget_tokens']})")
    return "\n".join(lines) + "\n"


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
        f"- **Key config / tooling files (EXTRACTED):** {', '.join(c['path'] for c in (graph.get('important_configs') or [])[:15]) or 'none found'}",
        f"- **Active ignore files (EXTRACTED):** {', '.join(s.get('ignore_files') or []) or 'none'}",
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

    clues = graph.get("resource_clues") or {}
    if any(clues.values()):
        lines.extend(["", "## Detected resource clues (for `context/resources.yaml`, non-secret)", ""])
        if clues.get("mcp_servers"):
            lines.append("- **MCP server names (EXTRACTED):** " + ", ".join(f"`{m['name']}` ({m['source']})" for m in clues["mcp_servers"]))
        if clues.get("package_registries"):
            lines.append("- **Package registries (EXTRACTED, credentials stripped):** " + ", ".join(f"`{r['ecosystem']}` → `{r['url']}` ({r['source']})" for r in clues["package_registries"]))
        if clues.get("stack_versions"):
            lines.append("- **Detected runtime/framework versions (EXTRACTED):** " + ", ".join(f"`{v['component']} {v['version']}` ({v['source']})" for v in clues["stack_versions"][:12]))
        if clues.get("compose_services"):
            lines.append("- **Compose services (EXTRACTED):** " + ", ".join(f"`{c['service']}` (`{c['image']}`)" for c in clues["compose_services"]))
        if clues.get("api_specs"):
            lines.append("- **API / contract specs (EXTRACTED):** " + ", ".join(f"`{a}`" for a in clues["api_specs"]))
        if clues.get("design_assets"):
            lines.append("- **Design system / tokens (EXTRACTED):** " + ", ".join(f"`{d}`" for d in clues["design_assets"]))
        if clues.get("seed_scripts"):
            lines.append("- **Seed scripts (EXTRACTED):** " + ", ".join(f"`{s}`" for s in clues["seed_scripts"]))

    lines.extend(["", "## Area dependency diagram", "", "```mermaid", render_mermaid(graph), "```"])
    return "\n".join(lines) + "\n"


def repo_root(path: Path) -> Path:
    resolved = path.resolve()
    try:
        out = subprocess.run(
            ["git", "--no-optional-locks", "rev-parse", "--show-toplevel"],
            cwd=resolved, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
        )
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return resolved


def configure_stdio() -> None:
    """Write UTF-8 even when a Windows console or pipe defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    probe = sub.add_parser("probe", help="look for application code or manifests without reading source contents")
    probe.add_argument("--root", type=Path, default=Path.cwd())
    probe.add_argument("--max-files", type=int, default=5000)
    for name in ("scan", "report", "mermaid"):
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd(), help="repository directory")
        p.add_argument("--scope", help="optional subdirectory for incremental/monorepo onboarding")
        p.add_argument("--cache", type=Path, help="optional cache file path (e.g. .agents/cache/repo-graph.json)")
        p.add_argument("--write-cache", action="store_true", help="update the cache file after scanning (planner/implementer only)")
        if name == "scan":
            p.add_argument("--compact", action="store_true", help="token-lean minified JSON omitting full nodes/edges arrays")
        else:
            p.add_argument("--compact", action="store_true", help="accepted for consistency; this output is already compact text")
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

    rmap = sub.add_parser("map", help="token-budgeted Personalized PageRank repo map with symbol outlines")
    rmap.add_argument("--focus", nargs="*", default=[], help="optional repo-relative files or directories to center PageRank on")
    rmap.add_argument("--budget", type=int, default=2048, help="approximate token budget (default: 2048, min: 128)")
    rmap.add_argument("--format", choices=("text", "json"), default="text", help="output format (default: text)")
    rmap.add_argument("--root", type=Path, default=Path.cwd())
    rmap.add_argument("--scope")
    rmap.add_argument("--cache", type=Path)
    rmap.add_argument("--write-cache", action="store_true")
    rmap.add_argument("--compact", action="store_true")

    args = parser.parse_args()
    try:
        if args.action == "probe":
            if args.max_files < 1:
                raise ValueError("--max-files must be positive")
            files, _, truncated, _ = walk_files(args.root.resolve(), max_files=args.max_files, probe=True)
            found = bool(files and product_marker(files[-1]))
            print(json.dumps({"state": "existing" if found else "uncertain" if truncated else "empty",
                              "files_checked": len(files)}))
            return 0
        root = repo_root(args.root)
        cache = args.cache
        if cache and not cache.is_absolute():
            cache = root / cache
        write_cache = getattr(args, "write_cache", False)
        compact = getattr(args, "compact", False)
        graph = scan_repository(
            root,
            scope=args.scope,
            cache_path=cache,
            write_cache=write_cache,
            include_symbols=(args.action == "map"),
        )
        if args.action == "scan":
            if compact:
                lean = {k: v for k, v in graph.items() if k not in {"nodes", "edges", "file_symbols"}}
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
        elif args.action == "map":
            rm = build_repo_map(graph, focus_args=args.focus, budget_tokens=args.budget)
            if args.format == "json":
                print(json.dumps(rm, separators=(",", ":")) if compact else json.dumps(rm, indent=2))
            else:
                print(render_repo_map_text(rm), end="")
        return 0
    except (OSError, ValueError) as exc:
        print(f"scan-repo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
