"""Automated tests for Mindshift core, markdown sync, and CLI."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from mindshift.cli import main as cli_main
from mindshift.core import MindshiftService


class MindshiftCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.svc = MindshiftService(data_dir=self.data_dir, notifications=False)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_schema_tables_exist(self) -> None:
        conn = sqlite3.connect(self.data_dir / "state.db")
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        finally:
            conn.close()
        self.assertTrue({"sessions", "tasks", "daily_anchors"}.issubset(tables))

    def test_mode_flow_meeting_pause_and_buffer_offer(self) -> None:
        # Start creation flowtime
        r1 = self.svc.start_session("criacao")
        self.assertEqual(r1.session.mode, "criacao")
        self.assertIsNone(r1.paused_session)

        # Enter meeting: should pause creation and store checkpoint on it
        r2 = self.svc.start_session("reuniao", note="Parei no parser SQLite")
        self.assertEqual(r2.session.mode, "reuniao")
        self.assertIsNotNone(r2.paused_session)
        assert r2.paused_session is not None
        self.assertEqual(r2.paused_session.mode, "criacao")
        self.assertEqual(r2.paused_session.checkpoint_note, "Parei no parser SQLite")

        context_md = (self.data_dir / "context_stack.md").read_text(encoding="utf-8")
        self.assertIn("Parei no parser SQLite", context_md)
        self.assertIn("Reunião", context_md)

        # Stop meeting: should suggest 10-min buffer and surface last checkpoint
        stop_res = self.svc.stop_session()
        self.assertTrue(stop_res.offer_buffer)
        self.assertIsNotNone(stop_res.last_checkpoint)
        assert stop_res.last_checkpoint is not None
        self.assertEqual(stop_res.last_checkpoint.checkpoint_note, "Parei no parser SQLite")

    def test_capture_and_mode_filtered_tasks(self) -> None:
        self.svc.add_task("Responder e-mails", mode="varredura")
        self.svc.add_task("Escrever módulo core", mode="criacao", is_anchor=True)
        captured = self.svc.capture("Ideia de prompt")

        inbox_md = (self.data_dir / "inbox.md").read_text(encoding="utf-8")
        self.assertIn("Ideia de prompt", inbox_md)

        # Active mode = criacao -> hides varredura and inbox
        self.svc.start_session("criacao")
        criacao_tasks = self.svc.list_tasks(respect_active_mode=True)
        self.assertEqual([t.title for t in criacao_tasks], ["Escrever módulo core"])

        # Switch to varredura -> shows only varredura
        self.svc.start_session("varredura")
        varredura_tasks = self.svc.list_tasks(respect_active_mode=True)
        self.assertEqual([t.title for t in varredura_tasks], ["Responder e-mails"])

        # Complete captured inbox item -> inbox.md updates
        self.svc.done_task(captured.id)
        inbox_md_after = (self.data_dir / "inbox.md").read_text(encoding="utf-8")
        self.assertIn("[x]", inbox_md_after)

    def test_daily_anchor_sync_with_anchor_task(self) -> None:
        task = self.svc.add_task("Fechar MVP Mindshift", mode="criacao", is_anchor=True)
        anchor = self.svc.get_daily_anchor()
        self.assertIsNotNone(anchor)
        assert anchor is not None
        self.assertEqual(anchor.anchor_task, "Fechar MVP Mindshift")
        self.assertFalse(anchor.completed)

        self.svc.done_task(task.id)
        anchor_done = self.svc.get_daily_anchor()
        assert anchor_done is not None
        self.assertTrue(anchor_done.completed)

    def test_cli_end_to_end_and_json_status(self) -> None:
        base = ["--data-dir", str(self.data_dir), "--no-notify"]

        def run_cli(*args: str) -> tuple[int, str]:
            buf = StringIO()
            with redirect_stdout(buf):
                code = cli_main([*base, *args])
            return code, buf.getvalue()

        code, out = run_cli("start", "criacao")
        self.assertEqual(code, 0)
        self.assertIn("Criação", out)

        code, out = run_cli("task", "add", "Planejar aula", "--mode", "criacao")
        self.assertEqual(code, 0)

        code, out = run_cli("task", "add", "Pagar boleto", "--mode", "varredura")
        self.assertEqual(code, 0)

        code, out = run_cli("task", "list")
        self.assertEqual(code, 0)
        self.assertIn("Planejar aula", out)
        self.assertNotIn("Pagar boleto", out)

        code, out = run_cli("capture", "Testar overlay")
        self.assertEqual(code, 0)

        code, out = run_cli("status", "--json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["active"]["mode"], "criacao")
        self.assertEqual(payload["tasks_count"], 1)

        code, out = run_cli("stop", "--note", "Falta revisar slides")
        self.assertEqual(code, 0)
        self.assertIn("Falta revisar slides", out)

        code, out = run_cli("summary")
        self.assertEqual(code, 0)
        self.assertIn("Resumo Mindshift", out)


if __name__ == "__main__":
    unittest.main()
