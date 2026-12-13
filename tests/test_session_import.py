"""Protocol fixtures for one selected interactive thread. No model or account access."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from aibb import dashboard, pack, session_import as imp, store

PRIVATE = "PRIVATE_IMPORT_CANARY"


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        self.project = self.root / PRIVATE
        self.project.mkdir()
        self.session = str(uuid4())
        self.meta = {"thread": {"id": self.session, "cwd": str(self.project),
                                "source": "cli", "cliVersion": "0.174.0", "preview": PRIVATE}}
        self.one = {"id": PRIVATE + "turn", "status": "completed", "startedAt": 1700000000,
                    "itemsView": "full", "items": [
                        {"type": "userMessage", "content": [PRIVATE]},
                        {"type": "fileChange", "id": PRIVATE + "patch", "status": "completed",
                         "changes": [{"path": str(self.project / PRIVATE), "diff": PRIVATE,
                                      "kind": {"type": "update", "move_path": PRIVATE + "new"}}]},
                        {"type": "commandExecution", "id": PRIVATE + "success", "status": "completed",
                         "command": PRIVATE, "aggregatedOutput": PRIVATE, "exitCode": 0},
                        {"type": "commandExecution", "id": PRIVATE + "failure", "status": "failed",
                         "exitCode": 1}]}
        self.two = {"id": PRIVATE + "other-turn", "status": "interrupted", "items": [
            {"type": "commandExecution", "id": PRIVATE + "interrupted", "status": "inProgress"}]}

    def reader(self, *pages):
        return AsyncMock(side_effect=[self.meta, *pages])

    def fetch(self, call):
        return asyncio.run(imp.read_turns(call, self.session, self.project))

    def save(self, db, *raw):
        call = self.reader({"data": list(raw), "nextCursor": None})
        return imp._save_turns(db, self.session, "build", self.fetch(call))

    def test_pagination_repeat_and_default_export_privacy(self):
        call = self.reader({"data": [self.one], "nextCursor": PRIVATE},
                           {"data": [self.two], "nextCursor": None})
        turns = self.fetch(call)
        self.assertEqual([args.args[0] for args in call.await_args_list],
                         ["thread/read", "thread/turns/list", "thread/turns/list"])
        self.assertEqual(call.await_args_list[0].args[1],
                         {"threadId": self.session, "includeTurns": False})
        self.assertEqual(call.await_args_list[2].args[1],
                         {"threadId": self.session, "itemsView": "full", "sortDirection": "asc",
                          "limit": 1, "cursor": PRIVATE})
        with store.open_store(self.state) as db:
            synthetic = store.start_run(db, "plan")
            first = imp._save_turns(db, self.session, "build", turns)
            repeat = imp._save_turns(db, self.session, "build", turns)
            self.assertEqual([r["result"] for r in repeat], ["unchanged"] * 2)
            self.assertEqual([r["run_id"] for r in first], [r["run_id"] for r in repeat])
            runs = [store.read_run(db, r["run_id"]) for r in first]
            self.assertEqual([r["state"] for r in runs], ["completed", "interrupted"])
            self.assertEqual([r["interactive_turn"]["position"] for r in runs], [1, 2])
            a, b = (r["interactive_turn"] for r in runs)
            self.assertEqual(a["session_alias"], b["session_alias"])
            self.assertIsNone(runs[1]["started_at"])
            self.assertEqual([i["ordinal"] for i in a["items"]], [2, 3, 4])
            self.assertEqual(a["items"][0]["changes"], [{"file_alias": 1, "kind": "update", "move_to_alias": 2}])
            self.assertEqual([i["exit_code"] for i in a["items"][1:]], [0, 1])
            self.assertIsNone(b["items"][0]["exit_code"])
            self.assertEqual(runs[0]["test_attempts"], [])
            self.assertEqual(store.read_run(db, synthetic)["source"], "synthetic")
            dashboard.generate(db, self.root / "page")
            pack.generate(db, self.root / "pack")
            pack.verify(self.root / "pack")
        output = json.loads((self.root / "pack/evidence.json").read_text())
        self.assertEqual(output["automatic_live_stream_capture"], "unverified")
        self.assertEqual(output["genuine_codex_capture"], "imported_interactive")
        for path in (self.root / "page", self.root / "pack/dashboard.html"):
            page = path.read_text()
            for term in ("Codex-reported activity", "Independent checks", "Exit 0", "Exit 1", "Exit code unknown",
                         "Imported interactive Codex session", "Interrupted", "File 1"):
                self.assertIn(term, page)
            self.assertEqual(page.count("2 commands · 1 succeeded · 1 failed · 1 file moved"), 1)
            self.assertEqual(page.count("1 command · 1 incomplete"), 1)
        for path in self.root.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for secret in (PRIVATE, str(self.project), self.session):
                    self.assertNotIn(secret.encode(), data)
        self.assertNotIn('"lookup"', json.dumps(output))

    def render_turn(self, items):
        with store.open_store(self.state) as db:
            result, = self.save(db, {**self.one, "items": items})
            turn = store.interactive_turn(db, result["run_id"])
        return dashboard.imported_html(turn)

    def test_completed_turn_keeps_mixed_outcomes_and_counts_distinct_files(self):
        items = deepcopy(self.one["items"])
        del items[1]["changes"][0]["kind"]["move_path"]
        items.append({**items[1], "id": "repeat-update"})
        html = self.render_turn(items)
        self.assertIn("Turn status Completed", html)
        self.assertIn("<strong>2 commands · 1 succeeded · 1 failed · 1 file updated</strong>", html)
        self.assertEqual(html.count("File 1 · Update"), 2)
        self.assertNotIn(PRIVATE, html)

    def test_command_summary_handles_partial_and_conflicting_evidence(self):
        outcomes = [("completed", 0), ("completed", 2), ("failed", None), ("failed", 0),
                    ("inProgress", None), ("declined", None), ("completed", None), (None, 0),
                    (None, None)]
        html = self.render_turn([
            {"type": "commandExecution", "id": str(i), "status": status, "exitCode": code}
            for i, (status, code) in enumerate(outcomes)
        ])
        self.assertIn("9 commands · 1 succeeded · 3 failed · 2 incomplete · 3 unknown", html)
        self.assertIn("Declined · Exit code unknown", html)

    def test_file_summary_separates_completed_operations_from_other_items(self):
        changes = [{"path": PRIVATE + str(i), "kind": {"type": kind}}
                   for i, kind in enumerate(("add", "add", "delete", "other"))]
        patch = {"type": "fileChange", "status": "completed", "changes": changes}
        html = self.render_turn([
            {**patch, "id": "applied"},
            {**patch, "id": "failed", "status": "failed",
             "changes": [{"path": PRIVATE, "kind": {"type": "update"}}]},
            {**patch, "id": "pending", "status": "inProgress"},
            {**patch, "id": "missing", "changes": None},
            {**patch, "id": "empty", "changes": []},
        ])
        self.assertIn("0 commands · 2 files added · 1 file deleted · 1 file with unknown change type", html)
        self.assertIn("1 file-change item failed · 1 file-change item incomplete", html)
        self.assertIn("1 file-change item with unknown details · 1 file-change item with no entries", html)
        self.assertNotIn("file updated", html)
        self.assertNotIn(PRIVATE, html)

    def test_turn_without_recorded_activity(self):
        html = self.render_turn([{"type": "userMessage", "content": [PRIVATE]}])
        self.assertIn("No recorded command or file-change items.", html)
        self.assertNotIn(PRIVATE, html)

    def test_interactive_sources_survive_replay_and_export(self):
        expected = {}
        peer = self.root / "peer"
        with store.open_store(self.state) as db, patch.object(imp, "_installation", return_value=peer):
            for source in ("cli", "vscode"):
                session = str(uuid4())
                self.meta["thread"].update(id=session, source=source, cliVersion="0.177.4")
                self.write_peer(peer, {"result": {"data": [self.one], "nextCursor": None}})
                first, = imp.import_session(db, session, self.project, "build")
                repeat, = imp.import_session(db, session, self.project, "build")
                self.assertEqual(repeat, {**first, "result": "unchanged"})
                run = store.read_run(db, first["run_id"])
                self.assertEqual(run["source"], "imported_interactive")
                self.assertEqual(run["interactive_turn"]["session_source"], source)
                expected[run["id"]] = source
            dashboard.generate(db, self.root / "page")
            pack.generate(db, self.root / "pack")
            pack.verify(self.root / "pack")
        data = json.loads((self.root / "pack/evidence.json").read_text())
        runs = [entry["run"] for entry in data["runs"]]
        self.assertEqual({r["id"]: r["interactive_turn"]["session_source"] for r in runs}, expected)
        for path in (self.root / "page", self.root / "pack/dashboard.html"):
            page = path.read_text()
            self.assertEqual(page.count("Source CLI"), 1)
            self.assertEqual(page.count("Source VS Code"), 1)
            self.assertNotIn(PRIVATE, page)

    def test_unsupported_or_missing_source_stops_before_turn_access(self):
        thread = dict(self.meta["thread"])
        del thread["source"]
        thread["threadSource"] = "cli"  # Analytics metadata cannot authorize an import.
        invalid = ("exec", "appServer", "unknown", "CLI", "vscode ", "", PRIVATE,
                   {"subAgent": {}}, {"custom": "cli"}, ["vscode"], None, False)
        for fields in [{}] + [{"source": value} for value in invalid]:
            with self.subTest(fields=fields):
                call = AsyncMock(return_value={"thread": {**thread, **fields}})
                with self.assertRaisesRegex(imp.ImportFailure, "^expected an interactive CLI or VS Code thread$"):
                    self.fetch(call)
                call.assert_awaited_once_with("thread/read", {"threadId": self.session, "includeTurns": False})

    def test_changed_session_source_cannot_rewrite_or_extend_history(self):
        self.meta["thread"]["source"] = "vscode"
        with store.open_store(self.state) as db:
            first, = self.save(db, {**self.one, "status": "inProgress"})
            original = store.read_run(db, first["run_id"])
            self.meta["thread"]["source"] = "cli"
            with self.assertRaisesRegex(imp.ImportFailure, "source conflicts"):
                self.save(db, self.one, self.two)
            self.assertEqual(store.read_run(db, first["run_id"]), original)
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 1)

    def test_v6_session_keeps_evidence_and_requires_matching_cli_replay(self):
        with store.open_store(self.state) as db:
            first, = self.save(db, self.one)
            original = store.read_run(db, first["run_id"])
            # Reproduce v6, which checked for CLI but did not store the source.
            db.execute("ALTER TABLE imported_sessions DROP COLUMN session_source")
            db.execute("PRAGMA user_version = 6")
        with store.open_store(self.state) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 7)
            migrated = store.read_run(db, first["run_id"])
            self.assertIsNone(migrated["interactive_turn"]["session_source"])
            self.assertIn("Source Unknown", dashboard.imported_html(migrated["interactive_turn"]))
            self.meta["thread"]["source"] = "vscode"
            with self.assertRaisesRegex(imp.ImportFailure, "source conflicts"):
                self.save(db, self.one)
            self.meta["thread"]["source"] = "cli"
            with self.assertRaisesRegex(imp.ImportFailure, "snapshot conflicts"):
                self.save(db, {**self.one, "status": "failed"})
            self.assertEqual(store.read_run(db, first["run_id"]), migrated)
            repeat, = self.save(db, self.one)
            self.assertEqual(repeat, {**first, "result": "unchanged"})
            self.assertEqual(store.read_run(db, first["run_id"]), original)

    def test_scope_checked_before_turn_access(self):
        for field, value in (("id", str(uuid4())), ("cwd", "/unrelated"), ("cliVersion", "0.177.5"),
                             ("cliVersion", "0.174.0-beta"), ("cliVersion", None), ("cliVersion", [])):
            with self.subTest(field=field):
                meta = {**self.meta["thread"], field: value}
                call = AsyncMock(return_value={"thread": meta})
                with self.assertRaises(imp.ImportFailure):
                    self.fetch(call)
                self.assertEqual(call.await_count, 1)

    def test_malformed_or_repeating_pages_never_commit_a_prefix(self):
        for second in ({"data": [self.two], "nextCursor": "cursor"},
                       {"data": [self.one], "nextCursor": None},
                       {"data": [{**self.two, "itemsView": "summary"}], "nextCursor": None},
                       {"data": [self.two]}):
            call = self.reader({"data": [self.one], "nextCursor": "cursor"}, second)
            async def collect(selected, project):
                return await imp.read_turns(call, selected, project)
            with store.open_store(self.state) as db, patch.object(imp, "_collect", collect):
                with self.assertRaises(imp.ImportFailure):
                    imp.import_session(db, self.session, self.project, "build")
                self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 0)

    def test_incomplete_turn_can_finish_once_and_cannot_be_rewritten(self):
        pending = {**self.two, "status": "inProgress"}
        final = deepcopy(pending)
        final["status"] = "failed"
        final["items"][0].update(status="failed", exitCode=7)
        with store.open_store(self.state) as db:
            first, = self.save(db, pending)
            self.assertEqual(first["state"], "incomplete")
            with self.assertRaisesRegex(ValueError, "synthetic"):
                store.append_event(db, first["run_id"], 1, "turn.completed")
            updated, = self.save(db, final)
            self.assertEqual(updated, {**first, "state": "failed", "result": "updated"})
            with self.assertRaisesRegex(imp.ImportFailure, "conflicts"):
                self.save(db, pending)
            saved = store.read_run(db, first["run_id"])
            self.assertEqual(saved["interactive_turn"]["items"][0]["exit_code"], 7)
            self.assertEqual(saved["events"], [])

    def test_conflict_rolls_back_updates_from_earlier_turns(self):
        with store.open_store(self.state) as db:
            first, _ = self.save(db, {**self.one, "status": None}, self.two)
            with self.assertRaises(imp.ImportFailure):
                self.save(db, self.one, {**self.two, "id": "different"})
            self.assertEqual(store.read_run(db, first["run_id"])["state"], "incomplete")

    def test_concurrent_import_has_one_run_and_empty_snapshot_preserves_it(self):
        turns = self.fetch(self.reader({"data": [self.one], "nextCursor": None}))

        def write():
            with store.open_store(self.state) as db:
                return imp._save_turns(db, self.session, "build", turns)[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            writers = [pool.submit(write) for _ in range(2)]
            a, b = [writer.result() for writer in writers]
        self.assertEqual(a["run_id"], b["run_id"])
        self.assertCountEqual([a["result"], b["result"]], ["added", "unchanged"])
        with store.open_store(self.state) as db:
            with self.assertRaises(imp.ImportFailure):
                self.save(db)
            self.assertEqual(store.read_run(db, a["run_id"])["state"], "completed")

    def test_invalid_numeric_codes_and_outside_paths(self):
        for replacement in ({"exitCode": True}, {"exitCode": "0"}, {"cwd": "/unrelated"}):
            raw = deepcopy(self.one)
            raw["items"][-1].update(replacement)
            with self.assertRaises(imp.ImportFailure):
                self.fetch(self.reader({"data": [raw], "nextCursor": None}))
    def test_move_destination_scope_and_conflicts(self):
        for fields in ({"move_path": "../other"}, {"move_path": str(self.root / "other")},
                       {"move_path": ""}, {"move_path": 1}, {"move_path": "bad\0path"},
                       {"movePath": "../other"}, {"move_path": "new", "movePath": "../other"},
                       {"move_path": "../other", "movePath": "new"}, {"type": "add", "move_path": "new"}):
            with self.subTest(fields=fields):
                raw = deepcopy(self.one)
                raw["items"][1]["changes"][0]["kind"] = {"type": "update", **fields}
                with self.assertRaises(imp.ImportFailure):
                    self.fetch(self.reader({"data": [raw], "nextCursor": None}))

    def test_null_move_and_legacy_replay(self):
        raw = deepcopy(self.one)
        kind = raw["items"][1]["changes"][0]["kind"]
        kind["move_path"] = None
        turn, = self.fetch(self.reader({"data": [raw], "nextCursor": None}))
        self.assertEqual(turn["items"][0]["changes"], [{"file_alias": 1, "kind": "update"}])
        del kind["move_path"]
        kind["movePath"] = PRIVATE + "new"
        with store.open_store(self.state) as db:
            first, = self.save(db, raw)
            repeat, = self.save(db, self.one)
            self.assertEqual(repeat, {**first, "result": "unchanged"})

    def write_peer(self, peer, response):
        # Run the actual stdio client against a disposable protocol peer.
        peer.write_text("""#!/usr/bin/python3
import json, os, sys
assert sys.argv[1:4] == ['app-server', '--listen', 'stdio://']
assert 'OPENAI_API_KEY' not in os.environ
for expected in ('initialize','initialized','thread/read','thread/turns/list'):
    msg=json.loads(sys.stdin.readline())
    assert msg['method']==expected
    if expected=='initialized': continue
    if expected=='thread/read':
        print(json.dumps({'id':msg['id'],'result':META}),flush=True)
    elif expected=='thread/turns/list':
        print(json.dumps({'id':msg['id'],**RESPONSE}),flush=True)
    else:
        print(json.dumps({'method':'notification','params':'PRIVATE_IMPORT_CANARY'}),flush=True)
        print(json.dumps({'id':msg['id'],'result':{}}),flush=True)
""".replace("META", repr(self.meta)).replace("RESPONSE", repr(response)))
        peer.chmod(0o700)

    def test_private_stdio_and_sanitized_rpc_errors(self):
        peer = self.root / "peer"
        self.write_peer(peer, {"error": {"message": PRIVATE}})
        with store.open_store(self.state) as db, patch.object(imp, "_installation", return_value=peer):
            with self.assertRaisesRegex(imp.ImportFailure, "^App Server rejected thread/turns/list$"):
                imp.import_session(db, self.session, self.project, "build")
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 0)

    @contextmanager
    def synthetic_installation(self):
        home = self.root / ".codex-personal"
        home.mkdir()
        package = self.root / ".nvm/versions/node/synthetic"
        launcher = package / "bin/codex"
        launcher.parent.mkdir(parents=True)
        launcher.touch()
        vendor = package / "node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl"
        binary = vendor / "bin/codex"
        binary.parent.mkdir(parents=True)
        binary.touch()
        with patch.dict("os.environ", {"CODEX_HOME": str(home), "PATH": str(launcher.parent)}), \
                patch.object(Path, "home", return_value=self.root), \
                patch("os.path.lexists", return_value=False):
            yield vendor / "codex-package.json", binary

    def test_supported_version_pairs_preserve_recorded_version_on_reimport(self):
        with self.synthetic_installation() as (manifest, peer), store.open_store(self.state) as db:
            for recorded, other in (("0.174.0", "0.177.4"), ("0.177.4", "0.174.0")):
                session = str(uuid4())
                self.meta["thread"].update(id=session, cliVersion=recorded)
                self.write_peer(peer, {"result": {"data": [self.one], "nextCursor": None}})
                for installed in (other, recorded):
                    with self.subTest(installed=installed, recorded=recorded):
                        manifest.write_text(json.dumps({"version": installed}))
                        result, = imp.import_session(db, session, self.project, "build")
                        if installed == other:
                            self.assertEqual(result["result"], "added")
                            first = result
                        else:
                            self.assertEqual(result, {**first, "result": "unchanged"})
                        turn = store.interactive_turn(db, result["run_id"])
                        self.assertEqual(turn["cli_version"], recorded)
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 2)

    def test_unsupported_installation_rejected_before_launch(self):
        with self.synthetic_installation() as (manifest, _), \
                patch.object(asyncio, "create_subprocess_exec") as launch:
            for version in ("0.173.0", "0.177.5", "0.177.4-beta", None, []):
                with self.subTest(version=version):
                    manifest.write_text(json.dumps({"version": version}))
                    with self.assertRaisesRegex(imp.ImportFailure, "supported Linux"):
                        asyncio.run(imp._collect(self.session, self.project))
            launch.assert_not_called()

    def test_changed_recorded_version_cannot_rewrite_or_extend_history(self):
        with store.open_store(self.state) as db:
            first, = self.save(db, self.one)
            self.meta["thread"]["cliVersion"] = "0.177.4"
            with self.assertRaisesRegex(imp.ImportFailure, "version conflicts"):
                self.save(db, self.one, self.two)
            self.assertEqual(store.interactive_turn(db, first["run_id"])["cli_version"], "0.174.0")
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 1)

    def test_personal_home_guard(self):
        with patch.dict("os.environ", {"CODEX_HOME": "/unrelated"}):
            with self.assertRaisesRegex(imp.ImportFailure, "personal Codex shell"):
                imp._installation()

    def test_v5_migration_preserves_revision_review_attempt_and_request(self):
        self.state.mkdir(mode=0o700)
        path = self.state / "evidence.sqlite3"
        path.touch(mode=0o600)
        db = sqlite3.connect(path)
        with db:
            for schema in (store.RUN_SCHEMA, store.EVENT_SCHEMA, store.REVISION_SCHEMA,
                           store.ATTEMPT_SCHEMA, *store.REVIEW_SCHEMA, store.REQUEST_SCHEMA):
                db.execute(schema)
            db.execute("INSERT INTO runs VALUES ('old','recorded','synthetic','build','completed')")
            db.execute("INSERT INTO events(run_id,ordinal,kind) VALUES ('old',1,'turn.completed')")
            db.execute("INSERT INTO revision_associations VALUES ('old','base','target','head',0,'date')")
            db.execute("INSERT INTO test_attempts VALUES ('attempt','old','target','check','def',NULL,"
                       "'start',NULL,'incomplete','reason',NULL)")
            db.execute("INSERT INTO reviews VALUES ('review','base','target','approved','reason',"
                       "'date','developer_confirmed')")
            db.execute("INSERT INTO review_runs VALUES ('review','old')")
            db.execute("INSERT INTO review_attempts VALUES ('review','attempt')")
            db.execute("INSERT INTO approved_requests VALUES ('old','request','date','developer_confirmed')")
            db.execute("PRAGMA user_version = 5")
        db.close()
        with store.open_store(self.state) as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            run = store.read_run(db, "old")
            self.assertEqual(run["events"][0]["kind"], "turn.completed")
            self.assertEqual(run["test_attempts"][0]["id"], "attempt")
            self.assertEqual(run["revision"]["target_commit"], "target")
            for table in ("reviews", "review_runs", "review_attempts", "approved_requests"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 1)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM runs WHERE id='old'")
