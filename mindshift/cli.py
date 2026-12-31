"""Command-line interface for Mindshift (Phase 1)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import MindshiftService, export_report_csv, format_duration
from .models import MODE_LABELS, REPORT_PERIODS, REPORT_PERIOD_LABELS, SESSION_MODES, TASK_MODES


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mindshift",
        description="Mindshift — produtividade por modos mentais para Linux.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Diretório de dados customizado (padrão: ~/.local/share/mindshift).",
    )
    parser.add_argument(
        "--no-notify",
        action="store_true",
        help="Desabilita notificações via notify-send.",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # start
    p_start = sub.add_parser("start", help="Inicia um modo mental.")
    p_start.add_argument("mode", choices=SESSION_MODES, help="Modo mental.")
    p_start.add_argument(
        "--note",
        "-n",
        default=None,
        help="Checkpoint da sessão atual (se houver) ou nota inicial.",
    )

    # stop
    p_stop = sub.add_parser("stop", help="Encerra a sessão ativa.")
    p_stop.add_argument("--note", "-n", default=None, help="Onde parei / próximo passo.")

    # checkpoint
    p_cp = sub.add_parser("checkpoint", help="Salva checkpoint na sessão ativa sem encerrá-la.")
    p_cp.add_argument("note", help="Texto do checkpoint.")

    # capture
    p_cap = sub.add_parser("capture", help="Captura rápida direto na Inbox.")
    p_cap.add_argument("idea", help="Texto da ideia ou tarefa rápida.")

    # task
    p_task = sub.add_parser("task", help="Gerencia tarefas orientadas a modo.")
    task_sub = p_task.add_subparsers(dest="task_command", required=True)

    pt_add = task_sub.add_parser("add", help="Adiciona uma tarefa.")
    pt_add.add_argument("title", help="Título da tarefa.")
    pt_add.add_argument("--mode", "-m", choices=TASK_MODES, default="inbox", help="Modo da tarefa.")
    pt_add.add_argument("--anchor", action="store_true", help="Define como âncora do dia.")

    pt_list = task_sub.add_parser("list", help="Lista tarefas (filtra pelo modo ativo por padrão).")
    pt_list.add_argument("--mode", "-m", choices=TASK_MODES, default=None, help="Filtrar por modo.")
    pt_list.add_argument("--all", action="store_true", help="Ignora o modo ativo e mostra todos os modos.")
    pt_list.add_argument("--done", action="store_true", help="Mostra apenas tarefas concluídas.")

    pt_done = task_sub.add_parser("done", help="Marca tarefa como concluída.")
    pt_done.add_argument("id", type=int, help="ID da tarefa.")

    pt_undo = task_sub.add_parser("undo", help="Reabre uma tarefa concluída.")
    pt_undo.add_argument("id", type=int, help="ID da tarefa.")

    pt_del = task_sub.add_parser("delete", help="Remove uma tarefa.")
    pt_del.add_argument("id", type=int, help="ID da tarefa.")

    pt_anchor = task_sub.add_parser("anchor", help="Alterna a flag is_anchor de uma tarefa.")
    pt_anchor.add_argument("id", type=int, help="ID da tarefa.")

    # anchor
    p_anchor = sub.add_parser("anchor", help="Define ou exibe a âncora do dia.")
    p_anchor.add_argument("text", nargs="?", default=None, help="Texto da entrega mínima do dia.")
    p_anchor.add_argument("--done", action="store_true", help="Marca a âncora de hoje como concluída.")
    p_anchor.add_argument("--undo", action="store_true", help="Desmarca a âncora de hoje.")

    # status
    p_status = sub.add_parser("status", help="Exibe o estado atual (compatível com Waybar/Polybar).")
    p_status.add_argument("--json", action="store_true", help="Saída em JSON.")

    # summary
    p_summary = sub.add_parser("summary", help="Resumo do dia.")
    p_summary.add_argument("--date", default=None, help="Data no formato YYYY-MM-DD.")

    # report
    p_report = sub.add_parser("report", help="Relatório de tempo trabalhado por área.")
    p_report.add_argument(
        "--period",
        "-p",
        choices=REPORT_PERIODS,
        default="day",
        help="Período: day, week, month, year ou custom.",
    )
    p_report.add_argument("--date", default=None, help="Data de referência (YYYY-MM-DD).")
    p_report.add_argument("--start", default=None, help="Data inicial (YYYY-MM-DD, para --period custom).")
    p_report.add_argument("--end", default=None, help="Data final (YYYY-MM-DD, para --period custom).")
    p_report.add_argument(
        "--mode",
        "-m",
        choices=SESSION_MODES,
        action="append",
        default=None,
        help="Filtrar por área (pode repetir).",
    )
    p_report.add_argument("--json", action="store_true", help="Saída em JSON.")
    p_report.add_argument("--csv", type=Path, default=None, help="Exportar sessões filtradas para CSV.")

    # gui
    sub.add_parser("gui", help="Abre a interface desktop minimalista (PySide6).")

    return parser


def _print_status_human(service: MindshiftService) -> None:
    snap = service.get_status()
    if snap.today_anchor:
        mark = "✓" if snap.today_anchor.completed else "○"
        print(f"Âncora: {mark} {snap.today_anchor.anchor_task}")

    if snap.active_session:
        sess = snap.active_session
        label = MODE_LABELS.get(sess.mode, sess.mode)
        if snap.remaining_seconds is not None:
            if snap.is_overdue:
                timer = f"-{format_duration(abs(snap.remaining_seconds))} (esgotado)"
            else:
                timer = f"{format_duration(snap.remaining_seconds)} restantes"
        else:
            timer = f"{format_duration(snap.elapsed_seconds)} (flowtime)"
        print(f"Modo ativo: {label} [{sess.mode}] · {timer}")
        if sess.checkpoint_note:
            print(f"Checkpoint: {sess.checkpoint_note}")
    else:
        print("Modo ativo: nenhum")

    if snap.last_checkpoint and (
        not snap.active_session or snap.active_session.id != snap.last_checkpoint.id
    ):
        cp = snap.last_checkpoint
        cp_label = MODE_LABELS.get(cp.mode, cp.mode)
        print(f"Último checkpoint ({cp_label}): {cp.checkpoint_note}")

    if snap.visible_tasks:
        scope = (
            MODE_LABELS.get(snap.active_session.mode, snap.active_session.mode)
            if snap.active_session and snap.active_session.mode != "buffer"
            else "todas"
        )
        print(f"\nTarefas visíveis ({scope}):")
        for t in snap.visible_tasks:
            star = " ★" if t.is_anchor else ""
            print(f"  [ ] #{t.id:<3} ({t.mode}) {t.title}{star}")
    else:
        print("\nNenhuma tarefa pendente neste contexto.")


def _print_status_json(service: MindshiftService) -> None:
    snap = service.get_status()
    if snap.active_session:
        sess = snap.active_session
        label = MODE_LABELS.get(sess.mode, sess.mode)
        if snap.remaining_seconds is not None:
            prefix = "-" if snap.is_overdue else ""
            clock = f"{prefix}{format_duration(abs(snap.remaining_seconds))}"
        else:
            clock = format_duration(snap.elapsed_seconds)
        text = f"{label} {clock}"
        css_class = f"mode-{sess.mode}" + (" overdue" if snap.is_overdue else "")
        active_dict = {
            "id": sess.id,
            "mode": sess.mode,
            "started_at": sess.started_at,
            "elapsed_seconds": snap.elapsed_seconds,
            "target_seconds": snap.target_seconds,
            "remaining_seconds": snap.remaining_seconds,
            "is_overdue": snap.is_overdue,
            "checkpoint_note": sess.checkpoint_note,
        }
    else:
        text = "Mindshift · Livre"
        css_class = "idle"
        active_dict = None

    payload = {
        "text": text,
        "class": css_class,
        "active": active_dict,
        "anchor": (
            {
                "date": snap.today_anchor.date,
                "anchor_task": snap.today_anchor.anchor_task,
                "completed": snap.today_anchor.completed,
            }
            if snap.today_anchor
            else None
        ),
        "tasks_count": len(snap.visible_tasks),
    }
    print(json.dumps(payload, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    service = MindshiftService(
        data_dir=args.data_dir,
        notifications=not args.no_notify,
    )

    try:
        if args.command == "start":
            res = service.start_session(args.mode, note=args.note)
            if res.paused_session:
                p = res.paused_session
                p_label = MODE_LABELS.get(p.mode, p.mode)
                print(
                    f"Sessão anterior pausada: {p_label} ({format_duration(p.duration_seconds)})"
                    + (f" — checkpoint: {p.checkpoint_note}" if p.checkpoint_note else "")
                )
            label = MODE_LABELS.get(res.session.mode, res.session.mode)
            print(f"Sessão iniciada: {label} [{res.session.mode}] às {res.session.started_at}")

        elif args.command == "stop":
            res = service.stop_session(note=args.note)
            label = MODE_LABELS.get(res.session.mode, res.session.mode)
            print(f"Sessão encerrada: {label} ({format_duration(res.session.duration_seconds)})")
            if res.session.checkpoint_note:
                print(f"Checkpoint salvo: {res.session.checkpoint_note}")
            if res.offer_buffer:
                print("Sugestão pós-reunião: execute `mindshift start buffer` para 10 min de respiro.")
            if res.last_checkpoint:
                lc = res.last_checkpoint
                lc_label = MODE_LABELS.get(lc.mode, lc.mode)
                print(f"Retomar depois ({lc_label}): {lc.checkpoint_note}")

        elif args.command == "checkpoint":
            sess = service.update_active_checkpoint(args.note)
            print(f"Checkpoint atualizado na sessão #{sess.id}: {sess.checkpoint_note}")

        elif args.command == "capture":
            task = service.capture(args.idea)
            print(f"Capturado na Inbox: #{task.id} {task.title}")

        elif args.command == "task":
            if args.task_command == "add":
                task = service.add_task(args.title, mode=args.mode, is_anchor=args.anchor)
                star = " ★" if task.is_anchor else ""
                print(f"Tarefa criada: #{task.id} ({task.mode}) {task.title}{star}")

            elif args.task_command == "list":
                status = "done" if args.done else "todo"
                respect_mode = (not args.all) and (args.mode is None)
                tasks = service.list_tasks(
                    mode=args.mode,
                    status=status,
                    respect_active_mode=respect_mode,
                )
                if not tasks:
                    print("Nenhuma tarefa encontrada.")
                    return 0
                for t in tasks:
                    box = "x" if t.status == "done" else " "
                    star = " ★" if t.is_anchor else ""
                    print(f"[{box}] #{t.id:<3} ({t.mode}) {t.title}{star}")

            elif args.task_command == "done":
                task = service.done_task(args.id)
                print(f"Concluída: #{task.id} {task.title}")

            elif args.task_command == "undo":
                task = service.undo_task(args.id)
                print(f"Reaberta: #{task.id} {task.title}")

            elif args.task_command == "delete":
                task = service.delete_task(args.id)
                print(f"Removida: #{task.id} {task.title}")

            elif args.task_command == "anchor":
                task = service.toggle_task_anchor(args.id)
                state = "definida como âncora ★" if task.is_anchor else "removida de âncora"
                print(f"Tarefa #{task.id} {state}: {task.title}")

        elif args.command == "anchor":
            if args.text:
                anchor = service.set_daily_anchor(args.text, completed=args.done)
                mark = "✓" if anchor.completed else "○"
                print(f"Âncora ({anchor.date}): {mark} {anchor.anchor_task}")
            elif args.done:
                anchor = service.complete_daily_anchor(completed=True)
                print(f"Âncora concluída ({anchor.date}): ✓ {anchor.anchor_task}")
            elif args.undo:
                anchor = service.complete_daily_anchor(completed=False)
                print(f"Âncora reaberta ({anchor.date}): ○ {anchor.anchor_task}")
            else:
                anchor = service.get_daily_anchor()
                if anchor:
                    mark = "✓" if anchor.completed else "○"
                    print(f"Âncora ({anchor.date}): {mark} {anchor.anchor_task}")
                else:
                    print("Nenhuma âncora definida para hoje.")

        elif args.command == "status":
            if args.json:
                _print_status_json(service)
            else:
                _print_status_human(service)

        elif args.command == "summary":
            s = service.get_summary(args.date)
            print(f"Resumo Mindshift — {s.date}")
            if s.today_anchor:
                mark = "✓" if s.today_anchor.completed else "○"
                print(f"Âncora: {mark} {s.today_anchor.anchor_task}")
            print(f"Tempo total: {format_duration(s.total_seconds)} ({len(s.sessions)} sessões)")
            if s.by_mode:
                print("\nPor modo:")
                for mode, secs in sorted(s.by_mode.items(), key=lambda kv: kv[1], reverse=True):
                    label = MODE_LABELS.get(mode, mode)
                    print(f"  - {label:<10} {format_duration(secs)}")
            if s.completed_tasks:
                print(f"\nTarefas concluídas ({len(s.completed_tasks)}):")
                for t in s.completed_tasks:
                    star = " ★" if t.is_anchor else ""
                    print(f"  [x] #{t.id:<3} ({t.mode}) {t.title}{star}")

        elif args.command == "report":
            report = service.get_report(
                period=args.period,
                reference_date=args.date,
                start_date=args.start,
                end_date=args.end,
                modes=args.mode,
            )
            if args.csv:
                saved = export_report_csv(report, args.csv)
                print(f"Relatório exportado para: {saved}")
            if args.json:
                payload = {
                    "period": report.period,
                    "start_date": report.start_date,
                    "end_date": report.end_date,
                    "selected_modes": report.selected_modes,
                    "total_seconds": report.total_seconds,
                    "session_count": report.session_count,
                    "by_mode": report.by_mode,
                    "session_counts_by_mode": report.session_counts_by_mode,
                    "completed_tasks_count": len(report.completed_tasks),
                    "by_date": [
                        {"date": d, "by_mode": bm, "total_seconds": tot}
                        for d, bm, tot in report.by_date
                    ],
                }
                print(json.dumps(payload, ensure_ascii=False))
            else:
                p_label = REPORT_PERIOD_LABELS.get(report.period, report.period)
                date_span = (
                    report.start_date
                    if report.start_date == report.end_date
                    else f"{report.start_date} a {report.end_date}"
                )
                print(f"Relatório Mindshift · {p_label} ({date_span})")
                print(
                    f"Total: {format_duration(report.total_seconds)} "
                    f"({report.session_count} sessões · {len(report.completed_tasks)} tarefas concluídas)"
                )
                if report.total_seconds > 0:
                    print("\nPor área:")
                    for mode, secs in sorted(report.by_mode.items(), key=lambda kv: kv[1], reverse=True):
                        if secs == 0 and report.session_counts_by_mode.get(mode, 0) == 0:
                            continue
                        pct = (secs / report.total_seconds) * 100
                        bar = "█" * max(1, int(round(pct / 5)))
                        label = MODE_LABELS.get(mode, mode)
                        cnt = report.session_counts_by_mode.get(mode, 0)
                        print(f"  {label:<10} {format_duration(secs):>8}  {pct:5.1f}%  {bar} ({cnt})")
                    if len(report.by_date) > 1:
                        print("\nPor dia:")
                        for day, _bm, tot in report.by_date:
                            print(f"  {day}  {format_duration(tot):>8}")
                else:
                    print("\nNenhuma sessão registrada para este filtro.")

        elif args.command == "gui":
            try:
                import PySide6  # noqa: F401
            except ImportError:
                from .gui_gtk import launch_gtk_gui

                return launch_gtk_gui(data_dir=args.data_dir, notifications=not args.no_notify)

            from .gui import launch_gui

            return launch_gui(data_dir=args.data_dir, notifications=not args.no_notify)

        return 0
    except (ValueError, RuntimeError, LookupError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
