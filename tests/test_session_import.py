"""Protocol fixtures for one selected interactive thread. No model or account access."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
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
                                "source": "cli", "cliVersion": imp.VERSION, "preview": PRIVATE}}
        self.one = {"id": PRIVATE + "turn", "status": "completed", "startedAt": 1700000000,
                    "itemsView": "full", "items": [
                        {"type": "userMessage", "content": [PRIVATE]},
                        {"type": "fileChange", "id": PRIVATE + "patch", "status": "completed",
                         "changes": [{"path": str(self.project / PRIVATE), "diff": PRIVATE,
                                      "kind": {"type": "update", "movePath": PRIVATE + "new"}}]},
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
            for term in ("Codex-reported activity", "Exit 0", "Exit 1", "Exit code unknown",
                         "Imported interactive Codex session", "Interrupted", "File 1"):
                self.assertIn(term, path.read_text())
        for path in self.root.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for secret in (PRIVATE, str(self.project), self.session):
                    self.assertNotIn(secret.encode(), data)
        self.assertNotIn('"lookup"', json.dumps(output))

    def test_scope_checked_before_turn_access(self):
        for field, value in (("id", str(uuid4())), ("cwd", "/unrelated"), ("source", "exec"),
                             ("source", {"subAgent": {}}), ("cliVersion", "unknown")):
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
        raw = deepcopy(self.one)
        raw["items"][1]["changes"][0]["kind"]["movePath"] = "../other"
        with self.assertRaisesRegex(imp.ImportFailure, "outside"):
            self.fetch(self.reader({"data": [raw], "nextCursor": None}))

    def test_private_stdio_and_sanitized_rpc_errors(self):
        # Run the actual stdio client against a disposable protocol peer.
        peer = self.root / "peer"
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
        print(json.dumps({'id':msg['id'],'error':{'message':'PRIVATE_IMPORT_CANARY'}}),flush=True)
    else:
        print(json.dumps({'method':'notification','params':'PRIVATE_IMPORT_CANARY'}),flush=True)
        print(json.dumps({'id':msg['id'],'result':{}}),flush=True)
""".replace("META", repr(self.meta)))
        peer.chmod(0o700)
        with store.open_store(self.state) as db, patch.object(imp, "_installation", return_value=peer):
            with self.assertRaisesRegex(imp.ImportFailure, "^App Server rejected thread/turns/list$"):
                imp.import_session(db, self.session, self.project, "build")
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 0)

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
