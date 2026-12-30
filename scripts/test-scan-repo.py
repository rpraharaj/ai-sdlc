#!/usr/bin/env python3
"""Regression tests for skills/onboard-codebase/scripts/scan_repo.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "skills/onboard-codebase/scripts/scan_repo.py"


def run_scan(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAN), *args, "--root", str(repo)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )


def build_sample_repo(base: Path) -> Path:
    (base / "packages/core").mkdir(parents=True)
    (base / "packages/api").mkdir(parents=True)
    (base / "packages/web").mkdir(parents=True)
    (base / "packages/api/tests").mkdir(parents=True)
    (base / ".github/workflows").mkdir(parents=True)
    (base / "docs/adr").mkdir(parents=True)
    (base / "docs/adr/0001-init.md").write_text("# ADR 0001\n", encoding="utf-8")

    (base / "package.json").write_text(json.dumps({
        "name": "sample-monorepo",
        "workspaces": ["packages/*"],
        "scripts": {"test": "pytest", "lint": "ruff check ."},
    }), encoding="utf-8")
    (base / "README.md").write_text("Run `npm run old-test` locally.\n", encoding="utf-8")
    (base / ".github/workflows/ci.yml").write_text(
        "jobs:\n  test:\n    steps:\n      - run: pytest -q\n", encoding="utf-8"
    )
    (base / ".env").write_text("SECRET_TOKEN=do-not-read-me\n", encoding="utf-8")
    (base / ".env.example").write_text("DATABASE_URL=\nAPP_ENV=dev\n", encoding="utf-8")
    (base / "packages/core/db.py").write_text("def connect():\n    return True\n", encoding="utf-8")
    (base / "packages/core/auth.py").write_text("from packages.core import db\n", encoding="utf-8")
    (base / "packages/api/orders.py").write_text(
        "from packages.core import db, auth\n", encoding="utf-8"
    )
    (base / "packages/api/billing.py").write_text(
        "from packages.core import db\nfrom packages.api import orders\n", encoding="utf-8"
    )
    (base / "packages/api/tests/test_orders.py").write_text(
        "from packages.api import orders\n", encoding="utf-8"
    )
    # Cross-boundary JS import in web
    (base / "packages/web/shared.ts").write_text("export const x = 1;\n", encoding="utf-8")
    (base / "packages/web/app.ts").write_text("import { x } from './shared';\n", encoding="utf-8")
    (base / "packages/web/leak.py").write_text("from packages.core import db\n", encoding="utf-8")
    (base / "packages/api/schema.sql").write_text("CREATE TABLE orders (id INT);\n", encoding="utf-8")
    return base


class ScanRepoTests(unittest.TestCase):
    def test_probe_detects_dotnet_manifests_without_source(self) -> None:
        for filename in ("App.sln", "App.csproj"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / filename).touch()
                self.assertEqual(json.loads(run_scan(root, "probe").stdout)["state"], "existing")

    def test_bootstrap_probe_limit_is_uncertain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").touch()
            (root / "b.dart").touch()
            self.assertEqual(json.loads(run_scan(root, "probe", "--max-files", "1").stdout),
                             {"state": "uncertain", "files_checked": 1})
            self.assertEqual(json.loads(run_scan(root, "probe", "--max-files", "2").stdout),
                             {"state": "existing", "files_checked": 2})

    def test_scan_graph_god_nodes_drift_and_secret_exclusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_sample_repo(Path(tmp))
            res = run_scan(repo, "scan")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["summary"]["languages"]["python"], 6)
            self.assertEqual(data["summary"]["languages"]["typescript"], 2)
            # Secret file is never scanned or leaked; .env.example keys ARE extracted
            self.assertNotIn("do-not-read-me", res.stdout)
            self.assertNotIn(".env", data["nodes"])
            self.assertEqual(data["env_example_keys"][0]["keys"], ["APP_ENV", "DATABASE_URL"])
            # God node is packages/core/db.py (highest fan-in)
            self.assertEqual(data["god_nodes"][0]["node"], "packages/core/db.py")
            self.assertGreaterEqual(data["god_nodes"][0]["in_degree"], 3)
            # Surprising cross-boundary edge from packages/web to packages/core detected
            self.assertTrue(any(
                e["from"] == "packages/web/leak.py" and e["to"] == "packages/core/db.py"
                for e in data["surprising_connections"]
            ))
            # CI vs README drift detected as AMBIGUOUS
            self.assertTrue(data["command_drift"])
            self.assertEqual(data["command_drift"][0]["status"], "AMBIGUOUS")
            # Untested areas includes packages/core and packages/web, not packages/api
            self.assertIn("packages/core", data["untested_areas"])
            self.assertIn("packages/web", data["untested_areas"])
            self.assertNotIn("packages/api", data["untested_areas"])
            # Schemas and doc homes discovered
            self.assertTrue(any(s["path"] == "packages/api/schema.sql" for s in data["schemas"]))
            self.assertIn("docs", data["doc_homes"])

    def test_impact_path_report_mermaid_and_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_sample_repo(Path(tmp))
            imp = run_scan(repo, "impact", "packages/core/db.py", "--hops", "2")
            self.assertEqual(imp.returncode, 0, imp.stderr)
            imp_data = json.loads(imp.stdout)
            self.assertTrue(imp_data["is_god_node"])
            callers = {item["node"] for item in imp_data["impacted_dependents"]}
            self.assertIn("packages/api/orders.py", callers)
            self.assertIn("packages/api/billing.py", callers)

            pth = run_scan(repo, "path", "packages/api/billing.py", "packages/core/auth.py")
            self.assertEqual(pth.returncode, 0, pth.stderr)
            pth_data = json.loads(pth.stdout)
            self.assertTrue(pth_data["found"])
            self.assertEqual(
                pth_data["path"],
                ["packages/api/billing.py", "packages/api/orders.py", "packages/core/auth.py"],
            )

            rep = run_scan(repo, "report")
            self.assertEqual(rep.returncode, 0, rep.stderr)
            self.assertIn("## God Nodes", rep.stdout)
            self.assertIn("CI vs README drift", rep.stdout)

            mmd = run_scan(repo, "mermaid")
            self.assertEqual(mmd.returncode, 0, mmd.stderr)
            self.assertTrue(mmd.stdout.startswith("flowchart LR"))

            for text_command in ("report", "mermaid"):
                compact = run_scan(repo, text_command, "--compact")
                self.assertEqual(compact.returncode, 0, compact.stderr)
                self.assertEqual(compact.stdout, run_scan(repo, text_command).stdout)

            scoped = run_scan(repo, "scan", "--scope", "packages/web")
            self.assertEqual(scoped.returncode, 0, scoped.stderr)
            scoped_data = json.loads(scoped.stdout)
            self.assertEqual(scoped_data["scope"], "packages/web")
            self.assertTrue(all(n.startswith("packages/web/") for n in scoped_data["nodes"]))

    def test_dynamic_imports_comments_and_runtime_relationships(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in {
                "app/layout.tsx": "export default function Layout() {}",
                "app/page.tsx": "'use client'; const View = lazy(() => import('./view'));",
                "app/view.tsx": "fetch('/api/items')",
                "app/api/items/route.ts": "export {get as GET} from '../../../service'",
                "service.ts": "export const get = () => db.query('select * from catalog')",
                "migration.sql": "CREATE TABLE catalog (id INT)",
                "unused.ts": "// import x from './app/view'\n/* require('./app/view') */\nimport(name)",
            }.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body)
            result = json.loads(run_scan(root, "impact", "migration.sql", "--hops", "5").stdout)
            self.assertEqual([x["node"] for x in result["impacted_dependents"]],
                             ["service.ts", "app/api/items/route.ts", "app/view.tsx", "app/page.tsx"])
            self.assertEqual(result["impacted_dependents"][-1]["confidence"], "INFERRED")
            self.assertEqual(result["runtime_directives"], {"app/page.tsx": "client"})
            self.assertEqual(result["unknown_links"], 1)
            self.assertEqual(json.loads(run_scan(root, "impact", "app/layout.tsx").stdout)
                             ["impacted_dependents"][0]["node"], "app/page.tsx")

    def test_incremental_cache_is_opt_in_and_reused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_sample_repo(Path(tmp))
            cache = Path(".agents/cache/repo-graph.json")
            # Read-only by default: cache file is not created without --write-cache
            res1 = run_scan(repo, "scan", "--cache", str(cache))
            self.assertEqual(res1.returncode, 0, res1.stderr)
            self.assertFalse((repo / cache).exists())

            # With --write-cache, cache is persisted and reused on second scan
            res2 = run_scan(repo, "scan", "--cache", str(cache), "--write-cache")
            self.assertEqual(res2.returncode, 0, res2.stderr)
            self.assertTrue((repo / cache).is_file())
            self.assertEqual(json.loads(res2.stdout)["summary"]["cache_hits"], 0)

            res3 = run_scan(repo, "scan", "--cache", str(cache))
            self.assertEqual(res3.returncode, 0, res3.stderr)
            self.assertEqual(json.loads(res3.stdout)["summary"]["cache_hits"], 9)  # includes schema.sql

    def test_tsconfig_path_alias_and_compact_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "web/src/lib").mkdir(parents=True)
            (repo / "web/src/pages").mkdir(parents=True)
            (repo / "web/tsconfig.json").write_text(
                '// comment\n{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"],}}}\n',
                encoding="utf-8",
            )
            (repo / "web/src/lib/auth.ts").write_text("export const ok = true;\n", encoding="utf-8")
            (repo / "web/src/pages/home.tsx").write_text("import { ok } from '@/lib/auth';\n", encoding="utf-8")
            res = run_scan(repo, "scan")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertTrue(any(
                e["from"] == "web/src/pages/home.tsx" and e["to"] == "web/src/lib/auth.ts"
                for e in data["edges"]
            ))
            compact = run_scan(repo, "scan", "--compact")
            self.assertEqual(compact.returncode, 0, compact.stderr)
            cdata = json.loads(compact.stdout)
            self.assertNotIn("nodes", cdata)
            self.assertNotIn("edges", cdata)
            self.assertLess(len(compact.stdout), len(res.stdout))

    def test_workspace_package_aliases_and_non_secret_resource_clues(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "packages/ui/src").mkdir(parents=True)
            (repo / "apps/web/src").mkdir(parents=True)
            (repo / "docs/contracts").mkdir(parents=True)
            (repo / "scripts").mkdir(parents=True)
            (repo / "packages/ui/package.json").write_text(
                json.dumps({"name": "@acme/ui", "main": "src/index.ts"}), encoding="utf-8"
            )
            (repo / "packages/ui/src/index.ts").write_text("export const UI = 1;\n", encoding="utf-8")
            (repo / "packages/ui/src/button.ts").write_text("export const Btn = 1;\n", encoding="utf-8")
            (repo / "apps/web/src/page.tsx").write_text(
                "import { UI } from '@acme/ui';\nimport { Btn } from '@acme/ui/button';\n",
                encoding="utf-8",
            )
            (repo / ".mcp.json").write_text(
                json.dumps({"mcpServers": {"postgres-dev": {"env": {"DB_PASSWORD": "super-secret-value"}}}}),
                encoding="utf-8",
            )
            (repo / "docker-compose.yml").write_text(
                "services:\n  db:\n    image: postgres:16\n    environment:\n      POSTGRES_PASSWORD: secret-db-pass\n",
                encoding="utf-8",
            )
            (repo / "docs/contracts/openapi.yaml").write_text("openapi: 3.1.0\n", encoding="utf-8")
            (repo / "packages/ui/tokens.json").write_text("{}\n", encoding="utf-8")
            (repo / "scripts/seed_dev.py").write_text("print('seed')\n", encoding="utf-8")
            (repo / ".nvmrc").write_text("20.11.0\n", encoding="utf-8")
            (repo / ".npmrc").write_text(
                "registry=https://ci:leaked-pass@artifactory.corp.internal/npm/\n"
                "//artifactory.corp.internal/npm/:_authToken=secret-npm-token-xyz\n",
                encoding="utf-8",
            )
            (repo / "apps/web/package.json").write_text(
                json.dumps({"name": "@acme/web", "dependencies": {"@angular/core": "17.3.5"}}),
                encoding="utf-8",
            )

            res = run_scan(repo, "scan")
            self.assertEqual(res.returncode, 0, res.stderr)
            # Secrets from .mcp.json, .npmrc, and docker-compose.yml must NEVER appear in output
            self.assertNotIn("super-secret-value", res.stdout)
            self.assertNotIn("secret-db-pass", res.stdout)
            self.assertNotIn("leaked-pass", res.stdout)
            self.assertNotIn("secret-npm-token-xyz", res.stdout)
            data = json.loads(res.stdout)
            edge_pairs = {(e["from"], e["to"]) for e in data["edges"]}
            self.assertIn(("apps/web/src/page.tsx", "packages/ui/src/index.ts"), edge_pairs)
            self.assertIn(("apps/web/src/page.tsx", "packages/ui/src/button.ts"), edge_pairs)

            clues = data["resource_clues"]
            self.assertEqual([m["name"] for m in clues["mcp_servers"]], ["postgres-dev"])
            self.assertEqual([r["url"] for r in clues["package_registries"]], ["https://artifactory.corp.internal/npm/"])
            sv_pairs = {(v["component"], v["version"]) for v in clues["stack_versions"]}
            self.assertIn(("node", "20.11.0"), sv_pairs)
            self.assertIn(("@angular/core", "17.3.5"), sv_pairs)
            self.assertEqual([(c["service"], c["image"]) for c in clues["compose_services"]], [("db", "postgres:16")])
            self.assertIn("docs/contracts/openapi.yaml", clues["api_specs"])
            self.assertIn("packages/ui/tokens.json", clues["design_assets"])
            self.assertIn("scripts/seed_dev.py", clues["seed_scripts"])

            rep = run_scan(repo, "report")
            self.assertEqual(rep.returncode, 0, rep.stderr)
            self.assertIn("Detected resource clues", rep.stdout)
            self.assertIn("Package registries", rep.stdout)
            self.assertIn("Detected runtime/framework versions", rep.stdout)
            self.assertNotIn("super-secret-value", rep.stdout)
            self.assertNotIn("secret-npm-token-xyz", rep.stdout)

    def test_gitignore_agentsignore_and_important_configs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "src").mkdir(parents=True)
            (repo / "fixtures/big").mkdir(parents=True)
            (repo / "ignored_dir").mkdir(parents=True)
            (repo / ".github").mkdir(parents=True)

            # Root .gitignore ignores ignored_dir/ and *.gen.py except keep.gen.py
            (repo / ".gitignore").write_text(
                "# comments ignored\nignored_dir/\n*.gen.py\n!keep.gen.py\n",
                encoding="utf-8",
            )
            # Nested .gitignore ignores local_scratch.py only inside src/
            (repo / "src/.gitignore").write_text("local_scratch.py\n", encoding="utf-8")
            # Optional .agentsignore excludes noisy fixtures/
            (repo / ".agentsignore").write_text("fixtures/\n", encoding="utf-8")

            (repo / "src/app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            (repo / "src/local_scratch.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "src/skip.gen.py").write_text("x = 2\n", encoding="utf-8")
            (repo / "src/keep.gen.py").write_text("def kept():\n    return 3\n", encoding="utf-8")
            (repo / "ignored_dir/noise.py").write_text("x = 4\n", encoding="utf-8")
            (repo / "fixtures/big/dump.py").write_text("x = 5\n", encoding="utf-8")
            # Important tooling/config files
            (repo / "ruff.toml").write_text("line-length = 100\n", encoding="utf-8")
            (repo / "playwright.config.ts").write_text("export default {};\n", encoding="utf-8")
            (repo / "vercel.json").write_text("{}\n", encoding="utf-8")
            (repo / ".github/CODEOWNERS").write_text("* @team\n", encoding="utf-8")

            res = run_scan(repo, "scan")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            nodes = set(data["nodes"])
            self.assertIn("src/app.py", nodes)
            self.assertIn("src/keep.gen.py", nodes)
            self.assertNotIn("src/local_scratch.py", nodes)
            self.assertNotIn("src/skip.gen.py", nodes)
            self.assertNotIn("ignored_dir/noise.py", nodes)
            self.assertNotIn("fixtures/big/dump.py", nodes)
            self.assertEqual(
                data["summary"]["ignore_files"],
                [".agentsignore", ".gitignore", "src/.gitignore"],
            )

            cfg_paths = {c["path"]: c["category"] for c in data["important_configs"]}
            self.assertEqual(cfg_paths.get("ruff.toml"), "lint")
            self.assertEqual(cfg_paths.get("playwright.config.ts"), "test")
            self.assertEqual(cfg_paths.get("vercel.json"), "deploy")
            self.assertEqual(cfg_paths.get(".github/CODEOWNERS"), "governance")

            rep = run_scan(repo, "report")
            self.assertEqual(rep.returncode, 0, rep.stderr)
            self.assertIn("Key config / tooling files", rep.stdout)
            self.assertIn("Active ignore files", rep.stdout)

    def test_pagerank_repo_map_focus_budget_and_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_sample_repo(Path(tmp))
            # Add richer symbols so Python class/methods & TS exports are verified
            (repo / "packages/core/db.py").write_text(
                "class Database:\n    def connect(self, dsn):\n        return True\n\ndef ping():\n    return 'ok'\n",
                encoding="utf-8",
            )
            (repo / "packages/web/shared.ts").write_text(
                "export interface UserState { id: string; }\nexport function loadUser(id: string) { return id; }\n",
                encoding="utf-8",
            )
            (repo / "packages/web/app.ts").write_text(
                "import { loadUser } from './shared';\nexport const renderApp = (id: string) => loadUser(id);\n",
                encoding="utf-8",
            )

            # 1. Global PageRank map (JSON): high-fan-in core/db.py ranks above tests
            res_global = run_scan(repo, "map", "--format", "json", "--compact")
            self.assertEqual(res_global.returncode, 0, res_global.stderr)
            gmap = json.loads(res_global.stdout)
            ranked_paths = [f["path"] for f in gmap["files"]]
            self.assertLess(
                ranked_paths.index("packages/core/db.py"),
                ranked_paths.index("packages/api/tests/test_orders.py"),
            )
            db_entry = next(f for f in gmap["files"] if f["path"] == "packages/core/db.py")
            db_sigs = [s["sig"] for s in db_entry["symbols"]]
            self.assertIn("class Database", db_sigs)
            self.assertIn("  def connect(self, dsn)", db_sigs)
            self.assertIn("def ping()", db_sigs)

            # 2. Focused Personalized PageRank: focusing web/app.ts lifts web/app.ts & web/shared.ts to the top
            res_focus = run_scan(repo, "map", "--focus", "packages/web/app.ts", "--format", "json")
            self.assertEqual(res_focus.returncode, 0, res_focus.stderr)
            fmap = json.loads(res_focus.stdout)
            top_two = [f["path"] for f in fmap["files"][:2]]
            self.assertEqual(top_two[0], "packages/web/app.ts")
            self.assertEqual(top_two[1], "packages/web/shared.ts")
            shared_sigs = [s["sig"] for s in fmap["files"][1]["symbols"]]
            self.assertIn("interface UserState", shared_sigs)
            self.assertIn("function loadUser(id: string)", shared_sigs)

            # 3. Tight token budget enforces truncation cleanly and renders readable text
            res_tight = run_scan(repo, "map", "--focus", "packages/web/app.ts", "--budget", "130")
            self.assertEqual(res_tight.returncode, 0, res_tight.stderr)
            self.assertIn("# Repo map:", res_tight.stdout)
            self.assertIn("packages/web/app.ts [focus]", res_tight.stdout)
            self.assertIn("omitted to stay within --budget 130", res_tight.stdout)

            # 4. Rejects invalid budget or unmatched focus
            bad_budget = run_scan(repo, "map", "--budget", "32")
            self.assertNotEqual(bad_budget.returncode, 0)
            bad_focus = run_scan(repo, "map", "--focus", "does/not/exist.py")
            self.assertNotEqual(bad_focus.returncode, 0)

    def test_extended_ecosystems_swift_dart_cpp_elixir_scala_terraform(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            # Swift
            (repo / "Sources/Core").mkdir(parents=True)
            (repo / "Package.swift").write_text("// swift-tools-version:5.9\n", encoding="utf-8")
            (repo / "Sources/Core/Auth.swift").write_text(
                "public struct AuthClient {}\npublic func signIn(user: String) -> Bool { return true }\n",
                encoding="utf-8",
            )
            (repo / "Sources/App.swift").write_text(
                "import Auth\npublic class AppCoordinator {}\n",
                encoding="utf-8",
            )
            # Dart / Flutter
            (repo / "lib/utils").mkdir(parents=True)
            (repo / "pubspec.yaml").write_text("name: sample_app\n", encoding="utf-8")
            (repo / "lib/utils/format.dart").write_text(
                "String formatMoney(int cents) => '$cents';\n",
                encoding="utf-8",
            )
            (repo / "lib/main.dart").write_text(
                "import 'package:sample_app/utils/format.dart';\nclass HomeScreen {}\n",
                encoding="utf-8",
            )
            # C++
            (repo / "include").mkdir(parents=True)
            (repo / "cpp").mkdir(parents=True)
            (repo / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n", encoding="utf-8")
            (repo / "include/math_util.hpp").write_text("struct Vec2 {\n  int x;\n};\n", encoding="utf-8")
            (repo / "cpp/engine.cpp").write_text(
                '#include "../include/math_util.hpp"\nint step(int dt) {\n  return dt;\n}\n',
                encoding="utf-8",
            )
            # Elixir
            (repo / "lib/billing").mkdir(parents=True)
            (repo / "mix.exs").write_text("defmodule Sample.MixProject do\nend\n", encoding="utf-8")
            (repo / "lib/billing/invoice.ex").write_text(
                "defmodule Billing.Invoice do\n  def total(items), do: length(items)\nend\n",
                encoding="utf-8",
            )
            (repo / "lib/billing/checkout.ex").write_text(
                "defmodule Billing.Checkout do\n  alias Billing.Invoice\n  def run(x), do: Invoice.total(x)\nend\n",
                encoding="utf-8",
            )
            # Scala
            (repo / "src/main/scala/acme").mkdir(parents=True)
            (repo / "build.sbt").write_text('name := "sample"\n', encoding="utf-8")
            (repo / "src/main/scala/acme/Ledger.scala").write_text(
                "object Ledger {\n  def balance(id: String): Int = 0\n}\n",
                encoding="utf-8",
            )
            (repo / "src/main/scala/acme/Service.scala").write_text(
                "import acme.Ledger\nclass Service {\n  def check(id: String) = Ledger.balance(id)\n}\n",
                encoding="utf-8",
            )
            # Terraform
            (repo / "infra/modules/vpc").mkdir(parents=True)
            (repo / "infra/modules/vpc/main.tf").write_text(
                'resource "aws_vpc" "main" {}\noutput "vpc_id" {}\n',
                encoding="utf-8",
            )
            (repo / "infra/main.tf").write_text(
                'module "net" {\n  source = "./modules/vpc"\n}\n',
                encoding="utf-8",
            )

            res = run_scan(repo, "scan")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            langs = data["summary"]["languages"]
            for expected_lang in ("swift", "dart", "cpp", "elixir", "scala", "terraform"):
                self.assertGreaterEqual(langs.get(expected_lang, 0), 2, f"missing {expected_lang}: {langs}")

            edges = {(e["from"], e["to"]) for e in data["edges"]}
            self.assertIn(("lib/main.dart", "lib/utils/format.dart"), edges)
            self.assertIn(("cpp/engine.cpp", "include/math_util.hpp"), edges)
            self.assertIn(("lib/billing/checkout.ex", "lib/billing/invoice.ex"), edges)
            self.assertIn(("src/main/scala/acme/Service.scala", "src/main/scala/acme/Ledger.scala"), edges)
            self.assertIn(("infra/main.tf", "infra/modules/vpc/main.tf"), edges)

            manifest_kinds = {p["kind"] for p in data["packages"]}
            for kind in ("swift", "dart-flutter", "cpp-cmake", "elixir", "scala-sbt"):
                self.assertIn(kind, manifest_kinds)

            map_res = run_scan(repo, "map", "--format", "json", "--compact")
            self.assertEqual(map_res.returncode, 0, map_res.stderr)
            sym_by_path = {f["path"]: [s["name"] for s in f["symbols"]] for f in json.loads(map_res.stdout)["files"]}
            self.assertIn("AuthClient", sym_by_path.get("Sources/Core/Auth.swift", []))
            self.assertIn("HomeScreen", sym_by_path.get("lib/main.dart", []))
            self.assertIn("Billing.Invoice", sym_by_path.get("lib/billing/invoice.ex", []))
            self.assertIn("aws_vpc.main", sym_by_path.get("infra/modules/vpc/main.tf", []))


if __name__ == "__main__":
    unittest.main()
