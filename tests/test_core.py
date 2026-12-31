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
from mindshift.core import (
    MindshiftService,
    compute_report_range,
    export_report_csv,
    shift_reference_date,
)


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

        code, out = run_cli("report", "--period", "week", "--json")
        self.assertEqual(code, 0)
        rep = json.loads(out)
        self.assertEqual(rep["period"], "week")
        self.assertGreaterEqual(rep["session_count"], 1)

    def test_tasks_persist_across_restart_and_sync_tasks_md(self) -> None:
        t1 = self.svc.add_task("Implementar relatório", mode="criacao", is_anchor=True)
        t2 = self.svc.add_task("Responder clientes", mode="varredura")
        self.svc.capture("Revisar ideia de UX")

        tasks_md = (self.data_dir / "tasks.md").read_text(encoding="utf-8")
        self.assertIn("Implementar relatório", tasks_md)
        self.assertIn("Responder clientes", tasks_md)
        self.assertIn("Revisar ideia de UX", tasks_md)

        # Simulate app restart / computer reboot with a fresh service instance
        restarted = MindshiftService(data_dir=self.data_dir, notifications=False)
        pending = restarted.list_tasks(mode=None, status="todo")
        self.assertEqual({t.id for t in pending}, {t1.id, t2.id, pending[-1].id})

        # Simulate next day with no daily_anchors row for today
        with restarted.db.connect() as conn:
            conn.execute("DELETE FROM daily_anchors")
        anchor = restarted.get_daily_anchor()
        self.assertIsNotNone(anchor)
        assert anchor is not None
        self.assertEqual(anchor.anchor_task, "Implementar relatório")
        self.assertFalse(anchor.completed)

        # Completing removes it from pending in tasks.md
        restarted.done_task(t1.id)
        tasks_md_after = (self.data_dir / "tasks.md").read_text(encoding="utf-8")
        self.assertIn("[x]", tasks_md_after)
        self.assertIn("Implementar relatório", tasks_md_after)

    def test_flow_switch_tracks_previous_stop_time_automatically(self) -> None:
        r1 = self.svc.start_session("criacao")
        with self.svc.db.connect() as conn:
            conn.execute(
                "UPDATE sessions SET started_at = '2026-12-30 10:00:00' WHERE id = ?",
                (r1.session.id,),
            )

        # Switch directly to reuniao without providing a note
        r2 = self.svc.start_session("reuniao")
        self.assertIsNotNone(r2.paused_session)
        assert r2.paused_session is not None
        self.assertEqual(r2.paused_session.mode, "criacao")
        self.assertIsNotNone(r2.paused_session.ended_at)
        self.assertIsNotNone(r2.paused_session.duration_seconds)
        self.assertGreater(r2.paused_session.duration_seconds or 0, 0)

        last_closed = self.svc.get_last_closed_session()
        self.assertIsNotNone(last_closed)
        assert last_closed is not None
        self.assertEqual(last_closed.id, r1.session.id)

    def test_report_ranges_filters_and_csv_export(self) -> None:
        # Range helpers
        self.assertEqual(
            compute_report_range("day", "2026-12-30"),
            ("2026-12-30", "2026-12-30"),
        )
        self.assertEqual(
            compute_report_range("week", "2026-12-30"),  # Wednesday
            ("2026-12-28", "2027-01-03"),
        )
        self.assertEqual(
            compute_report_range("month", "2026-02-15"),
            ("2026-02-01", "2026-02-28"),
        )
        self.assertEqual(
            compute_report_range("year", "2026-07-04"),
            ("2026-01-01", "2026-12-31"),
        )
        self.assertEqual(
            compute_report_range("custom", start_date="2026-12-10", end_date="2026-12-01"),
            ("2026-12-01", "2026-12-10"),
        )
        self.assertEqual(shift_reference_date("month", "2026-01-31", 1), "2026-02-28")

        # Seed sessions across days and areas
        with self.svc.db.connect() as conn:
            conn.executemany(
                "INSERT INTO sessions (mode, started_at, ended_at, duration_seconds, checkpoint_note) VALUES (?, ?, ?, ?, ?)",
                [
                    ("criacao", "2026-12-28 09:00:00", "2026-12-28 11:00:00", 7200, "API"),
                    ("varredura", "2026-12-28 11:00:00", "2026-12-28 11:30:00", 1800, "Emails"),
                    ("reuniao", "2026-12-29 14:00:00", "2026-12-29 15:00:00", 3600, "Daily"),
                    ("buffer", "2026-12-29 15:00:00", "2026-12-29 15:10:00", 600, None),
                    ("criacao", "2026-11-15 10:00:00", "2026-11-15 11:00:00", 3600, "Outro mês"),
                ],
            )
            conn.execute(
                "INSERT INTO tasks (title, mode, status, completed_at) VALUES (?, ?, 'done', ?)",
                ("Fechar spec", "criacao", "2026-12-28 10:55:00"),
            )

        week_rep = self.svc.get_report(period="week", reference_date="2026-12-29")
        self.assertEqual(week_rep.total_seconds, 13200)
        self.assertEqual(week_rep.session_count, 4)
        self.assertEqual(week_rep.by_mode["criacao"], 7200)
        self.assertEqual(week_rep.by_mode["reuniao"], 3600)
        self.assertEqual(len(week_rep.completed_tasks), 1)
        self.assertEqual(len(week_rep.by_date), 2)

        filtered = self.svc.get_report(
            period="month",
            reference_date="2026-12-01",
            modes=["criacao", "reuniao"],
        )
        self.assertEqual(filtered.total_seconds, 10800)
        self.assertEqual(filtered.session_count, 2)

        year_rep = self.svc.get_report(period="year", reference_date="2026-12-01")
        self.assertEqual(year_rep.total_seconds, 16800)
        self.assertEqual(year_rep.session_count, 5)

        csv_path = self.data_dir / "relatorio.csv"
        export_report_csv(week_rep, csv_path)
        csv_text = csv_path.read_text(encoding="utf-8")
        self.assertIn("data,area,inicio,fim,duracao_segundos,duracao_formatada,checkpoint", csv_text)
        self.assertIn("Criação", csv_text)
        self.assertIn("02:00:00", csv_text)


if __name__ == "__main__":
    unittest.main()
