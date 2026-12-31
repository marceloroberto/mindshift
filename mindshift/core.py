"""Decoupled business logic for Mindshift (used by CLI, GUI, Tray, Waybar)."""

from __future__ import annotations

import calendar
import csv
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from .db import Database, default_data_dir, now_iso, today_str
from .markdown_sync import sync_context_stack_md, sync_inbox_md, sync_tasks_md
from .models import (
    DailyAnchor,
    DailySummary,
    MODE_DURATIONS,
    MODE_LABELS,
    REPORT_PERIODS,
    SESSION_MODES,
    Session,
    StartSessionResult,
    StatusSnapshot,
    StopSessionResult,
    TASK_MODES,
    Task,
    TimeReport,
)
from .notifier import notify


def _parse_date(date_str: str) -> date:
    return date.fromisoformat(date_str.strip()[:10])


def compute_report_range(
    period: str = "day",
    reference_date: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> tuple[str, str]:
    """Compute inclusive (start_date, end_date) strings (YYYY-MM-DD) for a report period."""
    norm_period = period.strip().lower()
    if norm_period not in REPORT_PERIODS:
        allowed = ", ".join(REPORT_PERIODS)
        raise ValueError(f"Período inválido '{period}'. Use: {allowed}.")

    if norm_period == "custom":
        if not start_date and not end_date:
            ref = _parse_date(reference_date) if reference_date else date.today()
            return ref.isoformat(), ref.isoformat()
        d_start = _parse_date(start_date or end_date or today_str())
        d_end = _parse_date(end_date or start_date or today_str())
        if d_start > d_end:
            d_start, d_end = d_end, d_start
        return d_start.isoformat(), d_end.isoformat()

    ref = _parse_date(reference_date) if reference_date else date.today()
    if norm_period == "day":
        return ref.isoformat(), ref.isoformat()
    if norm_period == "week":
        monday = ref - timedelta(days=ref.weekday())
        sunday = monday + timedelta(days=6)
        return monday.isoformat(), sunday.isoformat()
    if norm_period == "month":
        last_day = calendar.monthrange(ref.year, ref.month)[1]
        return date(ref.year, ref.month, 1).isoformat(), date(ref.year, ref.month, last_day).isoformat()
    # year
    return date(ref.year, 1, 1).isoformat(), date(ref.year, 12, 31).isoformat()


def shift_reference_date(period: str, reference_date: str, delta: int) -> str:
    """Shift a YYYY-MM-DD reference date forward/backward by `delta` period units."""
    ref = _parse_date(reference_date)
    norm_period = period.strip().lower()
    if norm_period == "day":
        return (ref + timedelta(days=delta)).isoformat()
    if norm_period == "week":
        return (ref + timedelta(weeks=delta)).isoformat()
    if norm_period == "month":
        month_index = (ref.month - 1) + delta
        year = ref.year + month_index // 12
        month = month_index % 12 + 1
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(ref.day, last_day)).isoformat()
    if norm_period == "year":
        year = ref.year + delta
        last_day = calendar.monthrange(year, ref.month)[1]
        return date(year, ref.month, min(ref.day, last_day)).isoformat()
    return (ref + timedelta(days=delta)).isoformat()


def export_report_csv(report: TimeReport, output_path: Path) -> Path:
    """Export the sessions in a TimeReport to a UTF-8 CSV file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["data", "area", "inicio", "fim", "duracao_segundos", "duracao_formatada", "checkpoint"])
        now = datetime.now()
        for sess in report.sessions:
            secs = (
                sess.duration_seconds
                if sess.duration_seconds is not None
                else max(0, int((now - _parse_iso(sess.started_at)).total_seconds()))
            )
            writer.writerow(
                [
                    sess.started_at[:10],
                    MODE_LABELS.get(sess.mode, sess.mode),
                    sess.started_at,
                    sess.ended_at or "",
                    secs,
                    format_duration(secs),
                    sess.checkpoint_note or "",
                ]
            )
    return output_path


def format_duration(seconds: int | None) -> str:
    """Format seconds as HH:MM:SS or MM:SS."""
    if seconds is None:
        return "00:00"
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _parse_iso(ts: str) -> datetime:
    normalized = ts.replace("T", " ")
    return datetime.fromisoformat(normalized)


def _row_to_session(row: sqlite3.Row) -> Session:
    return Session(
        id=row["id"],
        mode=row["mode"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
        duration_seconds=row["duration_seconds"],
        checkpoint_note=row["checkpoint_note"],
    )


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        title=row["title"],
        mode=row["mode"],
        status=row["status"],
        is_anchor=bool(row["is_anchor"]),
        created_at=row["created_at"],
        completed_at=row["completed_at"],
    )


def _row_to_anchor(row: sqlite3.Row) -> DailyAnchor:
    return DailyAnchor(
        date=row["date"],
        anchor_task=row["anchor_task"],
        completed=bool(row["completed"]),
    )


class MindshiftService:
    """Core state machine for mental modes, mode-scoped tasks, and hybrid persistence."""

    def __init__(
        self,
        data_dir: Path | None = None,
        *,
        notifications: bool = True,
    ) -> None:
        self.data_dir = Path(data_dir) if data_dir else default_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db = Database(self.data_dir / "state.db")
        self.notifications = notifications

        # Ensure markdown mirrors exist on first run.
        if not (self.data_dir / "inbox.md").exists():
            self._sync_inbox()
        if not (self.data_dir / "tasks.md").exists():
            self._sync_tasks()
        if not (self.data_dir / "context_stack.md").exists():
            self._sync_context_stack()

    # ------------------------------------------------------------------
    # Sessions / Modes
    # ------------------------------------------------------------------

    def get_active_session(self) -> Session | None:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            return _row_to_session(row) if row else None

    def get_last_closed_session(self) -> Session | None:
        """Return the most recently ended session (used to surface automatic stop time/duration)."""
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE ended_at IS NOT NULL ORDER BY ended_at DESC, id DESC LIMIT 1"
            ).fetchone()
            return _row_to_session(row) if row else None

    def get_recent_checkpoints(self, limit: int = 10) -> list[Session]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM sessions
                WHERE checkpoint_note IS NOT NULL AND TRIM(checkpoint_note) != ''
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [_row_to_session(r) for r in rows]

    def get_last_checkpoint(self, *, exclude_session_id: int | None = None) -> Session | None:
        with self.db.connect() as conn:
            if exclude_session_id is not None:
                row = conn.execute(
                    """
                    SELECT * FROM sessions
                    WHERE checkpoint_note IS NOT NULL
                      AND TRIM(checkpoint_note) != ''
                      AND id != ?
                    ORDER BY id DESC
                    LIMIT 1
                    """,
                    (exclude_session_id,),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT * FROM sessions
                    WHERE checkpoint_note IS NOT NULL AND TRIM(checkpoint_note) != ''
                    ORDER BY id DESC
                    LIMIT 1
                    """
                ).fetchone()
            return _row_to_session(row) if row else None

    def _close_session_row(
        self,
        conn: sqlite3.Connection,
        session: Session,
        note: str | None = None,
    ) -> Session:
        ended_at = now_iso()
        elapsed = max(0, int((_parse_iso(ended_at) - _parse_iso(session.started_at)).total_seconds()))
        final_note = note.strip() if note and note.strip() else session.checkpoint_note
        conn.execute(
            """
            UPDATE sessions
            SET ended_at = ?, duration_seconds = ?, checkpoint_note = ?
            WHERE id = ?
            """,
            (ended_at, elapsed, final_note, session.id),
        )
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session.id,)).fetchone()
        return _row_to_session(row)

    def start_session(self, mode: str, *, note: str | None = None) -> StartSessionResult:
        """Start a new mental mode session.

        If another session is already active, it is gracefully closed and any provided
        `note` is saved as that interrupted session's checkpoint (pushing context).
        """
        mode = mode.strip().lower()
        if mode not in SESSION_MODES:
            allowed = ", ".join(SESSION_MODES)
            raise ValueError(f"Modo inválido '{mode}'. Use: {allowed}.")

        paused: Session | None = None
        clean_note = note.strip() if note and note.strip() else None

        with self.db.connect() as conn:
            active_row = conn.execute(
                "SELECT * FROM sessions WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if active_row:
                active = _row_to_session(active_row)
                paused = self._close_session_row(conn, active, note=clean_note)

            started_at = now_iso()
            # Store the note on the new session only if nothing was paused.
            new_note = None if paused else clean_note
            cursor = conn.execute(
                "INSERT INTO sessions (mode, started_at, checkpoint_note) VALUES (?, ?, ?)",
                (mode, started_at, new_note),
            )
            new_row = conn.execute(
                "SELECT * FROM sessions WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            new_session = _row_to_session(new_row)

        self._sync_context_stack()

        label = MODE_LABELS.get(mode, mode)
        target = MODE_DURATIONS.get(mode)
        if target:
            body = f"Timer de {target // 60} min iniciado."
        else:
            body = "Flowtime iniciado. Sem interrupções."
        if paused:
            paused_label = MODE_LABELS.get(paused.mode, paused.mode)
            body = f"{paused_label} pausado. {body}"
        notify(f"Mindshift · {label}", body, enabled=self.notifications)

        return StartSessionResult(session=new_session, paused_session=paused)

    def stop_session(self, *, note: str | None = None) -> StopSessionResult:
        """Stop the currently active session and save an optional checkpoint note."""
        with self.db.connect() as conn:
            active_row = conn.execute(
                "SELECT * FROM sessions WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if not active_row:
                raise RuntimeError("Nenhuma sessão ativa para encerrar.")
            active = _row_to_session(active_row)
            closed = self._close_session_row(conn, active, note=note)

        self._sync_context_stack()

        offer_buffer = closed.mode == "reuniao"
        last_cp = self.get_last_checkpoint(exclude_session_id=closed.id if not closed.checkpoint_note else None)

        label = MODE_LABELS.get(closed.mode, closed.mode)
        dur = format_duration(closed.duration_seconds)
        body = f"Encerrado após {dur}."
        if offer_buffer:
            body += " Sugestão: buffer de 10 min antes de retomar."
        notify(f"Mindshift · {label} concluído", body, enabled=self.notifications)

        return StopSessionResult(
            session=closed,
            offer_buffer=offer_buffer,
            last_checkpoint=last_cp,
        )

    def update_active_checkpoint(self, note: str) -> Session:
        """Save or update the checkpoint note on the active session without stopping it."""
        clean = note.strip()
        if not clean:
            raise ValueError("A nota de checkpoint não pode ser vazia.")
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if not row:
                raise RuntimeError("Nenhuma sessão ativa para salvar checkpoint.")
            conn.execute(
                "UPDATE sessions SET checkpoint_note = ? WHERE id = ?",
                (clean, row["id"]),
            )
            updated = conn.execute("SELECT * FROM sessions WHERE id = ?", (row["id"],)).fetchone()

        self._sync_context_stack()
        return _row_to_session(updated)

    # ------------------------------------------------------------------
    # Tasks (Golden Rule: title + mode + status + is_anchor)
    # ------------------------------------------------------------------

    def add_task(self, title: str, mode: str = "inbox", *, is_anchor: bool = False) -> Task:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("O título da tarefa não pode ser vazio.")
        mode = mode.strip().lower()
        if mode not in TASK_MODES:
            allowed = ", ".join(TASK_MODES)
            raise ValueError(f"Modo de tarefa inválido '{mode}'. Use: {allowed}.")

        with self.db.connect() as conn:
            if is_anchor:
                conn.execute("UPDATE tasks SET is_anchor = 0 WHERE is_anchor = 1")
            cursor = conn.execute(
                "INSERT INTO tasks (title, mode, status, is_anchor) VALUES (?, ?, 'todo', ?)",
                (clean_title, mode, 1 if is_anchor else 0),
            )
            if is_anchor:
                self._upsert_daily_anchor_conn(conn, today_str(), clean_title, completed=False)
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
            task = _row_to_task(row)

        if mode == "inbox":
            self._sync_inbox()
        self._sync_tasks()
        if is_anchor:
            self._sync_context_stack()
        return task

    def capture(self, idea: str) -> Task:
        """Quickly capture an idea directly into the Inbox without changing the active mode."""
        task = self.add_task(idea, mode="inbox", is_anchor=False)
        notify("Mindshift · Capturado", task.title, timeout_ms=3000, enabled=self.notifications)
        return task

    def list_tasks(
        self,
        *,
        mode: str | None = None,
        status: str | None = "todo",
        respect_active_mode: bool = False,
    ) -> list[Task]:
        """List tasks.

        When `respect_active_mode=True` and `mode` is None, automatically filters
        to the currently active session mode (hiding unrelated noise).
        """
        effective_mode = mode.strip().lower() if mode else None
        if effective_mode is None and respect_active_mode:
            active = self.get_active_session()
            if active and active.mode in TASK_MODES:
                effective_mode = active.mode

        if effective_mode is not None and effective_mode not in TASK_MODES:
            allowed = ", ".join(TASK_MODES)
            raise ValueError(f"Modo inválido '{effective_mode}'. Use: {allowed}.")

        clauses: list[str] = []
        params: list[object] = []

        if effective_mode is not None:
            clauses.append("mode = ?")
            params.append(effective_mode)
        if status is not None:
            clauses.append("status = ?")
            params.append(status)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM tasks {where} ORDER BY is_anchor DESC, id ASC"

        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_task(r) for r in rows]

    def set_task_status(self, task_id: int, done: bool) -> Task:
        new_status = "done" if done else "todo"
        completed_at = now_iso() if done else None
        with self.db.connect() as conn:
            existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not existing:
                raise LookupError(f"Tarefa #{task_id} não encontrada.")
            conn.execute(
                "UPDATE tasks SET status = ?, completed_at = ? WHERE id = ?",
                (new_status, completed_at, task_id),
            )
            if existing["is_anchor"]:
                self._upsert_daily_anchor_conn(
                    conn,
                    today_str(),
                    existing["title"],
                    completed=done,
                )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            task = _row_to_task(row)

        if task.mode == "inbox":
            self._sync_inbox()
        self._sync_tasks()
        if task.is_anchor:
            self._sync_context_stack()
        return task

    def done_task(self, task_id: int) -> Task:
        return self.set_task_status(task_id, True)

    def undo_task(self, task_id: int) -> Task:
        return self.set_task_status(task_id, False)

    def delete_task(self, task_id: int) -> Task:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                raise LookupError(f"Tarefa #{task_id} não encontrada.")
            task = _row_to_task(row)
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if task.mode == "inbox":
            self._sync_inbox()
        self._sync_tasks()
        return task

    def toggle_task_anchor(self, task_id: int) -> Task:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                raise LookupError(f"Tarefa #{task_id} não encontrada.")
            new_val = 0 if row["is_anchor"] else 1
            if new_val:
                conn.execute("UPDATE tasks SET is_anchor = 0 WHERE is_anchor = 1")
                self._upsert_daily_anchor_conn(
                    conn,
                    today_str(),
                    row["title"],
                    completed=(row["status"] == "done"),
                )
            conn.execute("UPDATE tasks SET is_anchor = ? WHERE id = ?", (new_val, task_id))
            updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            task = _row_to_task(updated)

        self._sync_tasks()
        self._sync_context_stack()
        return task

    # ------------------------------------------------------------------
    # Daily Anchor
    # ------------------------------------------------------------------

    def _upsert_daily_anchor_conn(
        self,
        conn: sqlite3.Connection,
        date_str: str,
        anchor_task: str,
        *,
        completed: bool = False,
    ) -> None:
        conn.execute(
            """
            INSERT INTO daily_anchors (date, anchor_task, completed)
            VALUES (?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                anchor_task = excluded.anchor_task,
                completed = excluded.completed
            """,
            (date_str, anchor_task, 1 if completed else 0),
        )

    def set_daily_anchor(
        self,
        anchor_task: str,
        *,
        date_str: str | None = None,
        completed: bool = False,
    ) -> DailyAnchor:
        clean = anchor_task.strip()
        if not clean:
            raise ValueError("A âncora do dia não pode ser vazia.")
        target_date = date_str or today_str()
        with self.db.connect() as conn:
            self._upsert_daily_anchor_conn(conn, target_date, clean, completed=completed)
            row = conn.execute(
                "SELECT * FROM daily_anchors WHERE date = ?", (target_date,)
            ).fetchone()
        self._sync_context_stack()
        return _row_to_anchor(row)

    def complete_daily_anchor(
        self,
        *,
        completed: bool = True,
        date_str: str | None = None,
    ) -> DailyAnchor:
        target_date = date_str or today_str()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM daily_anchors WHERE date = ?", (target_date,)
            ).fetchone()
            if not row:
                raise LookupError(f"Nenhuma âncora definida para {target_date}.")
            conn.execute(
                "UPDATE daily_anchors SET completed = ? WHERE date = ?",
                (1 if completed else 0, target_date),
            )
            updated = conn.execute(
                "SELECT * FROM daily_anchors WHERE date = ?", (target_date,)
            ).fetchone()
        self._sync_context_stack()
        return _row_to_anchor(updated)

    def get_daily_anchor(self, date_str: str | None = None) -> DailyAnchor | None:
        target_date = date_str or today_str()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM daily_anchors WHERE date = ?", (target_date,)
            ).fetchone()
            if row:
                return _row_to_anchor(row)
            # Keep surfacing an uncompleted anchor task across restarts/day changes until completed.
            if date_str is None:
                task_row = conn.execute(
                    "SELECT title FROM tasks WHERE is_anchor = 1 AND status = 'todo' ORDER BY id DESC LIMIT 1"
                ).fetchone()
                if task_row:
                    return DailyAnchor(date=target_date, anchor_task=task_row["title"], completed=False)
            return None

    # ------------------------------------------------------------------
    # Status & Summary
    # ------------------------------------------------------------------

    def get_status(self) -> StatusSnapshot:
        active = self.get_active_session()
        elapsed = 0
        target: int | None = None
        remaining: int | None = None
        is_overdue = False

        if active:
            elapsed = max(0, int((datetime.now() - _parse_iso(active.started_at)).total_seconds()))
            target = MODE_DURATIONS.get(active.mode)
            if target is not None:
                remaining = target - elapsed
                is_overdue = remaining < 0

        visible_tasks = self.list_tasks(status="todo", respect_active_mode=True)
        return StatusSnapshot(
            active_session=active,
            elapsed_seconds=elapsed,
            target_seconds=target,
            remaining_seconds=remaining,
            is_overdue=is_overdue,
            today_anchor=self.get_daily_anchor(),
            visible_tasks=visible_tasks,
            last_checkpoint=self.get_last_checkpoint(
                exclude_session_id=active.id if active else None
            ),
        )

    def get_summary(self, date_str: str | None = None) -> DailySummary:
        target_date = date_str or today_str()
        like_pattern = f"{target_date}%"
        with self.db.connect() as conn:
            session_rows = conn.execute(
                "SELECT * FROM sessions WHERE started_at LIKE ? ORDER BY id ASC",
                (like_pattern,),
            ).fetchall()
            done_rows = conn.execute(
                "SELECT * FROM tasks WHERE status = 'done' AND completed_at LIKE ? ORDER BY completed_at ASC",
                (like_pattern,),
            ).fetchall()

        sessions = [_row_to_session(r) for r in session_rows]
        completed_tasks = [_row_to_task(r) for r in done_rows]

        by_mode: dict[str, int] = {}
        total_seconds = 0
        now = datetime.now()
        for sess in sessions:
            if sess.duration_seconds is not None:
                secs = sess.duration_seconds
            else:
                secs = max(0, int((now - _parse_iso(sess.started_at)).total_seconds()))
            by_mode[sess.mode] = by_mode.get(sess.mode, 0) + secs
            total_seconds += secs

        return DailySummary(
            date=target_date,
            total_seconds=total_seconds,
            by_mode=by_mode,
            sessions=sessions,
            completed_tasks=completed_tasks,
            today_anchor=self.get_daily_anchor(target_date),
        )

    def get_report(
        self,
        *,
        period: str = "day",
        reference_date: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        modes: list[str] | tuple[str, ...] | None = None,
    ) -> TimeReport:
        """Aggregate worked time per area for day, week, month, year, or custom date range."""
        norm_period = period.strip().lower()
        range_start, range_end = compute_report_range(
            norm_period,
            reference_date=reference_date,
            start_date=start_date,
            end_date=end_date,
        )

        if modes is None:
            selected_modes = list(SESSION_MODES)
        else:
            selected_modes = []
            for m in modes:
                clean = m.strip().lower()
                if clean not in SESSION_MODES:
                    allowed = ", ".join(SESSION_MODES)
                    raise ValueError(f"Modo inválido '{m}'. Use: {allowed}.")
                if clean not in selected_modes:
                    selected_modes.append(clean)

        if not selected_modes:
            return TimeReport(
                period=norm_period,
                start_date=range_start,
                end_date=range_end,
                selected_modes=[],
                total_seconds=0,
                session_count=0,
                by_mode={},
                session_counts_by_mode={},
                by_date=[],
                sessions=[],
                completed_tasks=[],
            )

        placeholders = ", ".join("?" for _ in selected_modes)
        with self.db.connect() as conn:
            session_rows = conn.execute(
                f"""
                SELECT * FROM sessions
                WHERE substr(started_at, 1, 10) BETWEEN ? AND ?
                  AND mode IN ({placeholders})
                ORDER BY started_at ASC, id ASC
                """,
                (range_start, range_end, *selected_modes),
            ).fetchall()

            task_modes = [m for m in selected_modes if m in TASK_MODES]
            if task_modes:
                t_placeholders = ", ".join("?" for _ in task_modes)
                done_rows = conn.execute(
                    f"""
                    SELECT * FROM tasks
                    WHERE status = 'done'
                      AND completed_at IS NOT NULL
                      AND substr(completed_at, 1, 10) BETWEEN ? AND ?
                      AND mode IN ({t_placeholders})
                    ORDER BY completed_at ASC
                    """,
                    (range_start, range_end, *task_modes),
                ).fetchall()
            else:
                done_rows = []

        sessions = [_row_to_session(r) for r in session_rows]
        completed_tasks = [_row_to_task(r) for r in done_rows]

        by_mode: dict[str, int] = {m: 0 for m in selected_modes}
        session_counts_by_mode: dict[str, int] = {m: 0 for m in selected_modes}
        daily_map: dict[str, dict[str, int]] = {}
        total_seconds = 0
        now = datetime.now()

        for sess in sessions:
            if sess.duration_seconds is not None:
                secs = max(0, sess.duration_seconds)
            else:
                secs = max(0, int((now - _parse_iso(sess.started_at)).total_seconds()))
            by_mode[sess.mode] = by_mode.get(sess.mode, 0) + secs
            session_counts_by_mode[sess.mode] = session_counts_by_mode.get(sess.mode, 0) + 1
            day_key = sess.started_at[:10]
            if day_key not in daily_map:
                daily_map[day_key] = {}
            daily_map[day_key][sess.mode] = daily_map[day_key].get(sess.mode, 0) + secs
            total_seconds += secs

        by_date = [
            (d_key, modes_dict, sum(modes_dict.values()))
            for d_key, modes_dict in sorted(daily_map.items())
        ]

        return TimeReport(
            period=norm_period,
            start_date=range_start,
            end_date=range_end,
            selected_modes=selected_modes,
            total_seconds=total_seconds,
            session_count=len(sessions),
            by_mode=by_mode,
            session_counts_by_mode=session_counts_by_mode,
            by_date=by_date,
            sessions=sessions,
            completed_tasks=completed_tasks,
        )

    def notify_timer_finished(self, mode: str) -> bool:
        """Send a notification when a countdown timer (varredura/buffer) hits zero."""
        label = MODE_LABELS.get(mode, mode)
        if mode == "varredura":
            body = "Os 25 minutos de varredura acabaram. Encerre ou volte ao foco."
        elif mode == "buffer":
            body = "Buffer de 10 min concluído. Pronto para retomar o foco."
        else:
            body = "Tempo concluído."
        return notify(
            f"Mindshift · Tempo esgotado ({label})",
            body,
            urgency="normal",
            timeout_ms=10000,
            enabled=self.notifications,
        )

    # ------------------------------------------------------------------
    # Hybrid Markdown Persistence
    # ------------------------------------------------------------------

    def _sync_inbox(self) -> Path:
        inbox_tasks = self.list_tasks(mode="inbox", status=None)
        return sync_inbox_md(self.data_dir, inbox_tasks)

    def _sync_tasks(self) -> Path:
        all_tasks = self.list_tasks(mode=None, status=None)
        return sync_tasks_md(self.data_dir, all_tasks)

    def _sync_context_stack(self) -> Path:
        active = self.get_active_session()
        checkpoints = self.get_recent_checkpoints(limit=12)
        anchor = self.get_daily_anchor()
        return sync_context_stack_md(self.data_dir, active, checkpoints, anchor)
