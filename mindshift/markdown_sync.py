"""Automatic plain-text Markdown sync for inbox.md and context_stack.md."""

from __future__ import annotations

from pathlib import Path

from .models import DailyAnchor, MODE_DURATIONS, MODE_LABELS, Session, TASK_MODES, Task


def _format_duration(seconds: int | None) -> str:
    if seconds is None:
        return "0m"
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h{minutes:02d}m"
    if minutes > 0:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def sync_inbox_md(data_dir: Path, inbox_tasks: list[Task]) -> Path:
    """Write ~/.local/share/mindshift/inbox.md from current inbox tasks."""
    path = data_dir / "inbox.md"
    todo = [t for t in inbox_tasks if t.status == "todo"]
    done = [t for t in inbox_tasks if t.status == "done"]

    lines: list[str] = [
        "# Mindshift Inbox",
        "",
        "<!-- Arquivo gerado automaticamente pelo Mindshift. Não edite manualmente. -->",
        "",
    ]

    if todo:
        lines.append("## Pendentes")
        lines.append("")
        for task in todo:
            anchor = " ★" if task.is_anchor else ""
            lines.append(f"- [ ] `#{task.id}` {task.title}{anchor}")
        lines.append("")
    else:
        lines.append("_Inbox limpa._")
        lines.append("")

    if done:
        lines.append("## Concluídas")
        lines.append("")
        for task in done[:30]:
            completed = f" ({task.completed_at})" if task.completed_at else ""
            lines.append(f"- [x] `#{task.id}` {task.title}{completed}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def sync_tasks_md(data_dir: Path, all_tasks: list[Task]) -> Path:
    """Write ~/.local/share/mindshift/tasks.md with all tasks across every mode."""
    path = data_dir / "tasks.md"
    todo = [t for t in all_tasks if t.status == "todo"]
    done = [t for t in all_tasks if t.status == "done"]

    lines: list[str] = [
        "# Mindshift Tarefas",
        "",
        "<!-- Arquivo gerado automaticamente pelo Mindshift. Mantém todas as tarefas salvas no computador. -->",
        "",
    ]

    if todo:
        for mode in TASK_MODES:
            mode_tasks = [t for t in todo if t.mode == mode]
            if not mode_tasks:
                continue
            label = MODE_LABELS.get(mode, mode)
            lines.append(f"## {label} (Pendentes)")
            lines.append("")
            for task in mode_tasks:
                anchor = " ★" if task.is_anchor else ""
                lines.append(f"- [ ] `#{task.id}` {task.title}{anchor}")
            lines.append("")
    else:
        lines.append("_Nenhuma tarefa pendente._")
        lines.append("")

    if done:
        lines.append("## Concluídas recentemente")
        lines.append("")
        for task in done[-30:][::-1]:
            label = MODE_LABELS.get(task.mode, task.mode)
            completed = f" ({task.completed_at})" if task.completed_at else ""
            lines.append(f"- [x] `#{task.id}` [{label}] {task.title}{completed}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def sync_context_stack_md(
    data_dir: Path,
    active_session: Session | None,
    recent_checkpoints: list[Session],
    today_anchor: DailyAnchor | None,
) -> Path:
    """Write ~/.local/share/mindshift/context_stack.md with active context and checkpoints."""
    path = data_dir / "context_stack.md"
    lines: list[str] = [
        "# Mindshift Context Stack",
        "",
        "<!-- Arquivo gerado automaticamente pelo Mindshift. -->",
        "",
    ]

    if today_anchor:
        mark = "x" if today_anchor.completed else " "
        lines.extend(
            [
                f"## Âncora do Dia ({today_anchor.date})",
                "",
                f"- [{mark}] {today_anchor.anchor_task}",
                "",
            ]
        )

    lines.append("## Sessão Ativa")
    lines.append("")
    if active_session:
        label = MODE_LABELS.get(active_session.mode, active_session.mode)
        target = MODE_DURATIONS.get(active_session.mode)
        mode_desc = f"{_format_duration(target)} regressivo" if target else "Flowtime"
        lines.append(f"- **Modo:** {label} (`{active_session.mode}` — {mode_desc})")
        lines.append(f"- **Início:** {active_session.started_at}")
        if active_session.checkpoint_note:
            lines.append(f"- **Checkpoint:** {active_session.checkpoint_note}")
    else:
        lines.append("_Nenhuma sessão ativa no momento._")
    lines.append("")

    lines.append("## Pilha de Checkpoints Recentes")
    lines.append("")
    if recent_checkpoints:
        for sess in recent_checkpoints:
            label = MODE_LABELS.get(sess.mode, sess.mode)
            dur = _format_duration(sess.duration_seconds)
            stamp = sess.ended_at or sess.started_at
            note = sess.checkpoint_note or "—"
            lines.append(f"- **{stamp}** · {label} ({dur}) — {note}")
    else:
        lines.append("_Nenhum checkpoint registrado ainda._")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path
