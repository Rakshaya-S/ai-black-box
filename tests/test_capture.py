"""Synthetic JSONL inputs, with no Codex process."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from aibb.capture import MalformedStream, ingest_synthetic
from aibb.store import open_store, read_run, start_run


def line(kind, **fields):
    return (json.dumps({"type": kind, **fields}) + "\n").encode()


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name) / "state"

    def test_incremental_order_replay_outcomes_and_storage_privacy(self):
        marker = "SYNTHETIC_CAPTURE_PRIVATE_CANARY"
        command = {"type": "command_execution", "id": marker, "command": marker,
                   "aggregated_output": marker}
        records = [
            line("thread.started", thread_id=marker, prompt=marker, source="live"),
            line("turn.started"),
            line("item.started", item=command),
            line("item.completed", item={**command, "exit_code": 1, "status": "failed"}),
            line("item.completed", item={"type": "file_change", "id": "patch-" + marker,
                                         "status": "completed",
                                         "changes": [{"path": marker, "diff": marker}]}),
            line(marker, payload={"account": marker}),
            line("turn.completed", usage={"future_field": marker}),
        ]
        with open_store(self.state) as db:
            run_id = start_run(db, "build")

            def stream():
                yield records[0]
                with open_store(self.state) as reader:
                    self.assertEqual(read_run(reader, run_id)["events"][0]["alias"], 1)
                yield from records[1:]
                self.fail("read beyond the single terminal event")

            self.assertEqual(ingest_synthetic(db, run_id, stream()), "completed")
            self.assertEqual(ingest_synthetic(db, run_id, records), "completed")
            run = read_run(db, run_id)
            self.assertEqual(run["source"], "synthetic")
            events = run["events"]
            self.assertEqual([e["ordinal"] for e in events], list(range(1, 8)))
            self.assertEqual(events[2]["alias"], events[3]["alias"])
            self.assertEqual((events[3]["status"], events[3]["exit_code"]), ("failed", 1))
            self.assertEqual((events[4]["item_type"], events[4]["status"]),
                             ("file_change", "completed"))
            self.assertEqual(events[5]["kind"], "other")
            self.assertNotIn(marker, json.dumps(run))
        for path in self.state.iterdir():
            self.assertNotIn(marker.encode(), path.read_bytes())

    def test_invalid_records_leave_committed_prefix_incomplete(self):
        prefix = line("thread.started", thread_id="fixture")
        for invalid in (b'{"PRIVATE_PAYLOAD":\n', b"[]\n", b"\xff\n",
                        line("item.completed", item=[]), line("turn.completed").rstrip()):
            with self.subTest(invalid=invalid), open_store(self.state) as db:
                run = start_run(db, "build")
                with self.assertRaisesRegex(MalformedStream, "^malformed JSONL record at line 2$"):
                    ingest_synthetic(db, run, [prefix, invalid, line("turn.completed")])
                self.assertEqual(read_run(db, run)["state"], "incomplete")
                self.assertEqual(len(read_run(db, run)["events"]), 1)
                self.assertEqual(ingest_synthetic(db, run, [prefix, line("turn.failed")]), "failed")

    def test_eof_and_interruption_preserve_prefix(self):
        prefix = line("turn.started")

        def interrupted():
            yield prefix
            raise OSError("synthetic pipe failure")

        with open_store(self.state) as db:
            run = start_run(db, "build")
            self.assertEqual(ingest_synthetic(db, run, [prefix]), "incomplete")
            with self.assertRaises(OSError):
                ingest_synthetic(db, run, interrupted())
        with open_store(self.state) as db:
            saved = read_run(db, run)
            self.assertEqual(saved["state"], "incomplete")
            self.assertEqual(len(saved["events"]), 1)

    def test_cli_ingests_stdin_into_existing_synthetic_run(self):
        with open_store(self.state) as db:
            run = start_run(db, "build")
        result = subprocess.run([sys.executable, "-B", "-m", "aibb", "--state-dir",
                                 str(self.state), "ingest-synthetic", run],
                                input=line("turn.completed"), capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (0, b"completed\n"))
        with open_store(self.state) as db:
            self.assertEqual(read_run(db, run)["state"], "completed")
