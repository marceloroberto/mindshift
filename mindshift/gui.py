"""Minimalist PySide6 desktop interface for Mindshift (landscape beginner-friendly layout)."""

from __future__ import annotations

import sys
from pathlib import Path

from .core import MindshiftService, format_duration
from .models import (
    ANCHOR_HINT_TEXT,
    CAPTURE_HINT_TEXT,
    CHECKPOINT_HINT_TEXT,
    IDLE_GUIDE_TEXT,
    METHOD_BUTTON_LABEL,
    METHOD_DIALOG_TEXT,
    MODE_GUIDE,
    MODE_LABELS,
    QUICK_GUIDE_SECTIONS,
    TASKS_HINT_TEXT,
    TASK_MODES,
)
from .notifier import notify


DARK_STYLESHEET = """
QWidget {
    background-color: #111318;
    color: #e6e9ef;
    font-family: "Inter", "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 13px;
}
QFrame#card {
    background-color: #151922;
    border: 1px solid #252c3b;
    border-radius: 10px;
}
QFrame#anchorCard {
    background-color: #1b1a14;
    border: 1px solid #443b1e;
    border-radius: 10px;
}
QLabel#appTitle {
    font-size: 16px;
    font-weight: 700;
    color: #f8fafc;
}
QLabel#modeBadge {
    font-size: 11px;
    font-weight: 700;
    color: #93c5fd;
    background-color: #192234;
    border: 1px solid #2b3d5e;
    border-radius: 6px;
    padding: 3px 8px;
}
QLabel#cardTitle {
    font-size: 11px;
    font-weight: 700;
    color: #cbd5e1;
    background: transparent;
}
QLabel#anchorTitle {
    font-size: 11px;
    font-weight: 700;
    color: #fde68a;
    background: transparent;
}
QLabel#hintLabel {
    font-size: 11px;
    color: #94a3b8;
    background: transparent;
}
QLabel#timerLabel {
    font-size: 46px;
    font-weight: 700;
    color: #f8fafc;
    background: transparent;
}
QLabel#anchorLabel {
    color: #fef3c7;
    font-size: 13px;
    font-weight: 600;
    background: transparent;
}
QLabel#checkpointSaved {
    background-color: #11151d;
    border: 1px solid #273145;
    border-radius: 8px;
    padding: 8px 10px;
    color: #bfdbfe;
    font-size: 12px;
}
QLabel#guideCard {
    background-color: #121722;
    border: 1px solid #243047;
    border-radius: 8px;
    padding: 9px 10px;
    color: #cbd5e1;
    font-size: 12px;
}
QLabel#guidePanel {
    background-color: #131722;
    border: 1px solid #2a344a;
    border-radius: 10px;
    padding: 12px;
    color: #cbd5e1;
    font-size: 12px;
}
QPushButton {
    background-color: #1c212c;
    border: 1px solid #2b3344;
    border-radius: 8px;
    padding: 6px 12px;
    color: #e2e8f0;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #252c3b;
    border-color: #3b465c;
}
QPushButton:checked {
    background-color: #2563eb;
    border-color: #60a5fa;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#stopBtn {
    background-color: #2a1c21;
    border-color: #4c2732;
    color: #fda4af;
}
QPushButton#stopBtn:hover {
    background-color: #3b232b;
}
QPushButton#anchorBtn {
    background-color: #2b2617;
    border-color: #544720;
    color: #fde68a;
    padding: 4px 10px;
    font-size: 12px;
}
QLineEdit, QComboBox {
    background-color: #10131a;
    border: 1px solid #2a3142;
    border-radius: 8px;
    padding: 6px 10px;
    color: #f1f5f9;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #3b82f6;
}
QListWidget {
    background-color: #10131a;
    border: 1px solid #222836;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}
"""


def launch_gui(*, data_dir: Path | None = None, notifications: bool = True) -> int:
    """Start the minimalist landscape PySide6 desktop app."""
    try:
        from PySide6.QtCore import QEvent, Qt, QTimer
        from PySide6.QtGui import QAction, QIcon
        from PySide6.QtWidgets import (
            QApplication,
            QCheckBox,
            QComboBox,
            QFrame,
            QHBoxLayout,
            QInputDialog,
            QLabel,
            QLineEdit,
            QListWidget,
            QListWidgetItem,
            QMenu,
            QMessageBox,
            QPushButton,
            QSystemTrayIcon,
            QVBoxLayout,
            QWidget,
        )
    except ImportError:
        print(
            "PySide6 não está instalado.\n"
            "Instale em um venv ou no sistema e tente novamente:\n"
            "  pip install PySide6\n"
            "  # ou: pip install '.[gui]'",
            file=sys.stderr,
        )
        return 1

    service = MindshiftService(data_dir=data_dir, notifications=notifications)

    class MindshiftWindow(QWidget):
        def __init__(self) -> None:
            super().__init__()
            self.setWindowTitle("Mindshift")
            self.setMinimumSize(860, 520)
            self.resize(940, 560)
            self.setStyleSheet(DARK_STYLESHEET)

            self._notified_session_ids: set[int] = set()
            self._quitting = False
            self._tray_hint_shown = False
            self._build_ui()
            self._setup_tray()

            self._timer = QTimer(self)
            self._timer.setInterval(1000)
            self._timer.timeout.connect(self._tick)
            self._timer.start()

            self._refresh_all()

        def _make_card(self, object_name: str = "card") -> tuple[QFrame, QVBoxLayout]:
            frame = QFrame()
            frame.setObjectName(object_name)
            layout = QVBoxLayout(frame)
            layout.setContentsMargins(12, 12, 12, 12)
            layout.setSpacing(6)
            return frame, layout

        def _build_ui(self) -> None:
            root = QVBoxLayout(self)
            root.setContentsMargins(14, 14, 14, 14)
            root.setSpacing(12)

            # Header
            header = QHBoxLayout()
            app_title = QLabel("Mindshift")
            app_title.setObjectName("appTitle")
            header.addWidget(app_title)

            self.mode_badge = QLabel("LIVRE")
            self.mode_badge.setObjectName("modeBadge")
            header.addWidget(self.mode_badge)
            header.addStretch()

            self.method_btn = QPushButton(METHOD_BUTTON_LABEL)
            self.method_btn.setToolTip(
                "Saiba o que é o método Flowtime, quem criou e por que ele funciona."
            )
            self.method_btn.clicked.connect(self._show_method_info)
            header.addWidget(self.method_btn)

            self.help_btn = QPushButton("Guia rápido")
            self.help_btn.setCheckable(True)
            self.help_btn.setToolTip(
                "Mostrar/ocultar o resumo completo de quando e por que usar cada recurso."
            )
            self.help_btn.toggled.connect(lambda checked: self.guide_panel.setVisible(checked))
            header.addWidget(self.help_btn)

            self.pin_btn = QPushButton("Manter tela no topo")
            self.pin_btn.setCheckable(True)
            self.pin_btn.setToolTip(
                "Mantém o Mindshift sempre visível por cima de outras janelas."
            )
            self.pin_btn.toggled.connect(self._toggle_on_top)
            header.addWidget(self.pin_btn)
            root.addLayout(header)

            # Optional full quick-guide drawer
            guide_lines = [
                f"• {title}: {desc.replace(chr(10), '  |  ')}"
                for title, desc in QUICK_GUIDE_SECTIONS
            ]
            self.guide_panel = QLabel("\n".join(guide_lines))
            self.guide_panel.setObjectName("guidePanel")
            self.guide_panel.setWordWrap(True)
            self.guide_panel.setVisible(False)
            root.addWidget(self.guide_panel)

            # Two-column landscape body
            columns = QHBoxLayout()
            columns.setSpacing(12)
            root.addLayout(columns, stretch=1)

            # ---------------- LEFT COLUMN ----------------
            left_col = QVBoxLayout()
            left_col.setSpacing(12)
            columns.addLayout(left_col, stretch=5)

            # Card 1: Anchor
            anchor_card, anchor_layout = self._make_card("anchorCard")
            anchor_top = QHBoxLayout()
            anchor_title = QLabel("★ ÂNCORA DO DIA")
            anchor_title.setObjectName("anchorTitle")
            anchor_top.addWidget(anchor_title)
            anchor_top.addStretch()
            self.anchor_btn = QPushButton("Definir")
            self.anchor_btn.setObjectName("anchorBtn")
            self.anchor_btn.clicked.connect(self._define_anchor)
            anchor_top.addWidget(self.anchor_btn)
            anchor_layout.addLayout(anchor_top)

            anchor_hint = QLabel(ANCHOR_HINT_TEXT)
            anchor_hint.setObjectName("hintLabel")
            anchor_hint.setWordWrap(True)
            anchor_layout.addWidget(anchor_hint)

            anchor_row = QHBoxLayout()
            self.anchor_check = QCheckBox()
            self.anchor_check.toggled.connect(self._toggle_anchor_done)
            anchor_row.addWidget(self.anchor_check)
            self.anchor_label = QLabel("Nenhuma âncora definida ainda.")
            self.anchor_label.setObjectName("anchorLabel")
            self.anchor_label.setWordWrap(True)
            anchor_row.addWidget(self.anchor_label, stretch=1)
            anchor_layout.addLayout(anchor_row)
            left_col.addWidget(anchor_card)

            # Card 2: Timer & Modes
            timer_card, timer_layout = self._make_card("card")
            timer_title = QLabel("MODO ATUAL")
            timer_title.setObjectName("cardTitle")
            timer_layout.addWidget(timer_title)

            self.timer_label = QLabel("00:00")
            self.timer_label.setObjectName("timerLabel")
            self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            timer_layout.addWidget(self.timer_label)

            modes_row = QHBoxLayout()
            modes_row.setSpacing(6)
            self.mode_buttons: dict[str, QPushButton] = {}
            for mode in ("criacao", "varredura", "reuniao", "buffer"):
                guide = MODE_GUIDE[mode]
                btn = QPushButton(MODE_LABELS[mode])
                btn.setCheckable(True)
                btn.setToolTip(
                    f"{MODE_LABELS[mode]} — {guide['short']}\n"
                    f"Quando usar: {guide['when']}\n"
                    f"Por quê: {guide['why']}"
                )
                btn.clicked.connect(lambda _c=False, m=mode: self._start_mode(m))
                modes_row.addWidget(btn)
                self.mode_buttons[mode] = btn
            timer_layout.addLayout(modes_row)

            self.guide_card = QLabel(IDLE_GUIDE_TEXT)
            self.guide_card.setObjectName("guideCard")
            self.guide_card.setWordWrap(True)
            timer_layout.addWidget(self.guide_card)
            left_col.addWidget(timer_card, stretch=1)

            # Card 3: Checkpoint
            cp_card, cp_layout = self._make_card("card")
            cp_title = QLabel("CHECKPOINT (MARCADOR DE ONDE PAREI)")
            cp_title.setObjectName("cardTitle")
            cp_layout.addWidget(cp_title)

            cp_hint = QLabel(CHECKPOINT_HINT_TEXT)
            cp_hint.setObjectName("hintLabel")
            cp_hint.setWordWrap(True)
            cp_layout.addWidget(cp_hint)

            self.checkpoint_label = QLabel("Nenhum checkpoint salvo ainda.")
            self.checkpoint_label.setObjectName("checkpointSaved")
            self.checkpoint_label.setWordWrap(True)
            cp_layout.addWidget(self.checkpoint_label)

            ctrl_row = QHBoxLayout()
            self.checkpoint_input = QLineEdit()
            self.checkpoint_input.setPlaceholderText("Ex.: Parei na tela de login, falta validar...")
            self.checkpoint_input.returnPressed.connect(self._save_checkpoint)
            ctrl_row.addWidget(self.checkpoint_input, stretch=1)

            self.save_cp_btn = QPushButton("Salvar")
            self.save_cp_btn.clicked.connect(self._save_checkpoint)
            ctrl_row.addWidget(self.save_cp_btn)

            self.stop_btn = QPushButton("Encerrar")
            self.stop_btn.setObjectName("stopBtn")
            self.stop_btn.clicked.connect(self._stop_session)
            ctrl_row.addWidget(self.stop_btn)
            cp_layout.addLayout(ctrl_row)
            left_col.addWidget(cp_card)

            # ---------------- RIGHT COLUMN ----------------
            right_col = QVBoxLayout()
            right_col.setSpacing(12)
            columns.addLayout(right_col, stretch=4)

            # Card 4: Quick Capture
            cap_card, cap_layout = self._make_card("card")
            cap_title = QLabel("CAPTURA RÁPIDA → INBOX")
            cap_title.setObjectName("cardTitle")
            cap_layout.addWidget(cap_title)

            cap_hint = QLabel(CAPTURE_HINT_TEXT)
            cap_hint.setObjectName("hintLabel")
            cap_hint.setWordWrap(True)
            cap_layout.addWidget(cap_hint)

            cap_row = QHBoxLayout()
            self.capture_input = QLineEdit()
            self.capture_input.setPlaceholderText("Digite uma ideia e aperte Enter...")
            self.capture_input.returnPressed.connect(self._quick_capture)
            cap_row.addWidget(self.capture_input, stretch=1)

            cap_btn = QPushButton("Capturar")
            cap_btn.clicked.connect(self._quick_capture)
            cap_row.addWidget(cap_btn)
            cap_layout.addLayout(cap_row)
            right_col.addWidget(cap_card)

            # Card 5: Mode-scoped Tasks
            tasks_card, tasks_layout = self._make_card("card")
            list_header = QHBoxLayout()
            self.list_title = QLabel("TAREFAS")
            self.list_title.setObjectName("cardTitle")
            list_header.addWidget(self.list_title)
            list_header.addStretch()
            self.show_all_cb = QCheckBox("Ver todos os modos")
            self.show_all_cb.toggled.connect(lambda _c: self._refresh_tasks())
            list_header.addWidget(self.show_all_cb)
            tasks_layout.addLayout(list_header)

            tasks_hint = QLabel(TASKS_HINT_TEXT)
            tasks_hint.setObjectName("hintLabel")
            tasks_hint.setWordWrap(True)
            tasks_layout.addWidget(tasks_hint)

            self.task_list = QListWidget()
            tasks_layout.addWidget(self.task_list, stretch=1)

            add_row = QHBoxLayout()
            self.task_input = QLineEdit()
            self.task_input.setPlaceholderText("Nova tarefa...")
            self.task_input.returnPressed.connect(self._add_task)
            add_row.addWidget(self.task_input, stretch=1)

            self.task_mode_combo = QComboBox()
            for mode in TASK_MODES:
                self.task_mode_combo.addItem(MODE_LABELS[mode], userData=mode)
            add_row.addWidget(self.task_mode_combo)

            add_btn = QPushButton("+")
            add_btn.setFixedWidth(36)
            add_btn.clicked.connect(self._add_task)
            add_row.addWidget(add_btn)
            tasks_layout.addLayout(add_row)
            right_col.addWidget(tasks_card, stretch=1)

        def _setup_tray(self) -> None:
            if not QSystemTrayIcon.isSystemTrayAvailable():
                self.tray = None
                return
            icon = self.windowIcon()
            if icon.isNull():
                icon = QIcon.fromTheme("appointment-soon")
            self.tray = QSystemTrayIcon(icon, self)
            menu = QMenu()

            act_show = QAction("Mostrar Mindshift", self)
            act_show.triggered.connect(self._show_window)
            menu.addAction(act_show)
            menu.addSeparator()

            for mode in ("criacao", "varredura", "reuniao", "buffer"):
                act = QAction(f"Iniciar {MODE_LABELS[mode]}", self)
                act.triggered.connect(lambda _c=False, m=mode: self._start_mode(m))
                menu.addAction(act)

            act_stop = QAction("Encerrar sessão", self)
            act_stop.triggered.connect(self._stop_session)
            menu.addAction(act_stop)
            menu.addSeparator()

            act_quit = QAction("Sair", self)
            act_quit.triggered.connect(self._quit_app)
            menu.addAction(act_quit)

            self.tray.setContextMenu(menu)
            self.tray.activated.connect(self._on_tray_activated)
            self.tray.show()

        def _quit_app(self) -> None:
            self._quitting = True
            QApplication.instance().quit()

        def _hide_to_tray(self) -> None:
            self.hide()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                notify(
                    "Mindshift continua ativo",
                    "Minimizado para a bandeja do sistema. Clique no ícone para reabrir.",
                    timeout_ms=4000,
                    enabled=notifications,
                )

        def changeEvent(self, event) -> None:  # noqa: N802
            if (
                event.type() == QEvent.Type.WindowStateChange
                and not self._quitting
                and self.tray is not None
                and self.isMinimized()
            ):
                QTimer.singleShot(0, self._hide_to_tray)
            super().changeEvent(event)

        def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
            if reason == QSystemTrayIcon.ActivationReason.Trigger:
                if self.isVisible() and not self.isMinimized():
                    self.hide()
                else:
                    self._show_window()

        def _show_window(self) -> None:
            self.showNormal()
            self.show()
            self.raise_()
            self.activateWindow()

        def _show_method_info(self) -> None:
            QMessageBox.information(self, METHOD_BUTTON_LABEL, METHOD_DIALOG_TEXT)

        def _toggle_on_top(self, checked: bool) -> None:
            flags = self.windowFlags()
            if checked:
                flags |= Qt.WindowType.WindowStaysOnTopHint
            else:
                flags &= ~Qt.WindowType.WindowStaysOnTopHint
            self.setWindowFlags(flags)
            self.show()

        def _start_mode(self, mode: str) -> None:
            note: str | None = self.checkpoint_input.text().strip() or None
            active = service.get_active_session()
            if mode == "reuniao" and active and active.mode != "reuniao" and not note:
                text, ok = QInputDialog.getText(
                    self,
                    "Checkpoint antes da reunião",
                    f"Onde você parou em {MODE_LABELS.get(active.mode, active.mode)}?",
                )
                if not ok:
                    self._refresh_all()
                    return
                note = text.strip() or None

            service.start_session(mode, note=note)
            self.checkpoint_input.clear()
            self._refresh_all()

        def _stop_session(self) -> None:
            if not service.get_active_session():
                return
            note = self.checkpoint_input.text().strip() or None
            res = service.stop_session(note=note)
            self.checkpoint_input.clear()
            self._refresh_all()

            if res.offer_buffer:
                msg = "Deseja iniciar um buffer de 10 minutos para respirar antes de retomar o foco?"
                if res.last_checkpoint:
                    cp = res.last_checkpoint
                    msg += (
                        f"\n\nSeu último checkpoint ({MODE_LABELS.get(cp.mode, cp.mode)}):\n"
                        f"“{cp.checkpoint_note}”"
                    )
                reply = QMessageBox.question(
                    self,
                    "Reunião encerrada",
                    msg,
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    service.start_session("buffer")
                    self._refresh_all()

        def _save_checkpoint(self) -> None:
            note = self.checkpoint_input.text().strip()
            if not note:
                return
            if service.get_active_session():
                service.update_active_checkpoint(note)
                self.checkpoint_input.clear()
                self._refresh_all()

        def _quick_capture(self) -> None:
            text = self.capture_input.text().strip()
            if not text:
                return
            service.capture(text)
            self.capture_input.clear()
            self._refresh_tasks()

        def _add_task(self) -> None:
            title = self.task_input.text().strip()
            if not title:
                return
            mode = self.task_mode_combo.currentData()
            service.add_task(title, mode=mode)
            self.task_input.clear()
            self._refresh_tasks()

        def _toggle_task_done(self, task_id: int, checked: bool) -> None:
            service.set_task_status(task_id, checked)
            self._refresh_all()

        def _toggle_task_anchor(self, task_id: int) -> None:
            service.toggle_task_anchor(task_id)
            self._refresh_all()

        def _define_anchor(self) -> None:
            current = service.get_daily_anchor()
            initial = current.anchor_task if current else ""
            text, ok = QInputDialog.getText(
                self,
                "Âncora do dia",
                "Se você só conseguir concluir UMA coisa hoje, qual faz o dia valer a pena?",
                text=initial,
            )
            if ok and text.strip():
                service.set_daily_anchor(text.strip(), completed=False)
                self._refresh_all()

        def _toggle_anchor_done(self, checked: bool) -> None:
            if not service.get_daily_anchor():
                return
            service.complete_daily_anchor(completed=checked)
            self._refresh_all()

        def _refresh_all(self) -> None:
            self._tick()
            self._refresh_tasks()

        def _tick(self) -> None:
            snap = service.get_status()
            active = snap.active_session

            self.anchor_check.blockSignals(True)
            if snap.today_anchor:
                self.anchor_check.setEnabled(True)
                self.anchor_check.setChecked(snap.today_anchor.completed)
                status = " (concluída ✓)" if snap.today_anchor.completed else ""
                self.anchor_label.setText(f"{snap.today_anchor.anchor_task}{status}")
                self.anchor_btn.setText("Editar")
            else:
                self.anchor_check.setEnabled(False)
                self.anchor_check.setChecked(False)
                self.anchor_label.setText("Nenhuma âncora definida ainda.")
                self.anchor_btn.setText("Definir")
            self.anchor_check.blockSignals(False)

            for mode, btn in self.mode_buttons.items():
                btn.setChecked(bool(active and active.mode == mode))

            self.stop_btn.setEnabled(active is not None)
            self.save_cp_btn.setEnabled(active is not None)

            if active:
                label = MODE_LABELS.get(active.mode, active.mode)
                self.mode_badge.setText(label.upper())
                guide = MODE_GUIDE.get(active.mode)
                if guide:
                    self.guide_card.setText(
                        f"{label} ({guide['short']})\n"
                        f"Quando usar: {guide['when']}\n"
                        f"Por quê: {guide['why']}"
                    )
                if snap.remaining_seconds is not None:
                    prefix = "-" if snap.is_overdue else ""
                    clock = f"{prefix}{format_duration(abs(snap.remaining_seconds))}"
                    self.timer_label.setText(clock)
                    self.timer_label.setStyleSheet(
                        "font-size: 46px; font-weight: 700; background: transparent; color: "
                        + ("#fb7185;" if snap.is_overdue else "#f8fafc;")
                    )
                    if snap.is_overdue and active.id not in self._notified_session_ids:
                        self._notified_session_ids.add(active.id)
                        service.notify_timer_finished(active.mode)
                else:
                    self.timer_label.setText(format_duration(snap.elapsed_seconds))
                    self.timer_label.setStyleSheet(
                        "font-size: 46px; font-weight: 700; background: transparent; color: #f8fafc;"
                    )

                if active.checkpoint_note:
                    self.checkpoint_label.setText(f"Nesta sessão: “{active.checkpoint_note}”")
                elif snap.last_checkpoint:
                    lc = snap.last_checkpoint
                    self.checkpoint_label.setText(
                        f"Onde você parou ({MODE_LABELS.get(lc.mode, lc.mode)}): “{lc.checkpoint_note}”"
                    )
                else:
                    self.checkpoint_label.setText(
                        "Nenhum checkpoint salvo ainda. Escreva abaixo antes de parar."
                    )

                if self.tray:
                    self.tray.setToolTip(f"Mindshift · {label} {self.timer_label.text()}")
            else:
                self.mode_badge.setText("LIVRE")
                self.timer_label.setText("00:00")
                self.guide_card.setText(IDLE_GUIDE_TEXT)
                self.timer_label.setStyleSheet(
                    "font-size: 46px; font-weight: 700; background: transparent; color: #64748b;"
                )
                if snap.last_checkpoint:
                    lc = snap.last_checkpoint
                    self.checkpoint_label.setText(
                        f"Último checkpoint ({MODE_LABELS.get(lc.mode, lc.mode)}): “{lc.checkpoint_note}”"
                    )
                else:
                    self.checkpoint_label.setText(
                        "Nenhum checkpoint salvo ainda. Ele guarda onde você parou para voltar fácil."
                    )
                if self.tray:
                    self.tray.setToolTip("Mindshift · Livre")

        def _refresh_tasks(self) -> None:
            self.task_list.clear()
            active = service.get_active_session()
            respect_mode = not self.show_all_cb.isChecked()
            tasks = service.list_tasks(status="todo", respect_active_mode=respect_mode)

            if respect_mode and active and active.mode in TASK_MODES:
                self.list_title.setText(f"TAREFAS · {MODE_LABELS[active.mode].upper()}")
                idx = self.task_mode_combo.findData(active.mode)
                if idx >= 0 and not self.task_input.hasFocus():
                    self.task_mode_combo.setCurrentIndex(idx)
            else:
                self.list_title.setText("TAREFAS · TODOS OS MODOS")

            if not tasks:
                empty = QListWidgetItem("Nenhuma tarefa pendente neste contexto.")
                empty.setFlags(Qt.ItemFlag.NoItemFlags)
                self.task_list.addItem(empty)
                return

            for task in tasks:
                item = QListWidgetItem(self.task_list)
                row_widget = QWidget()
                row_layout = QHBoxLayout(row_widget)
                row_layout.setContentsMargins(2, 2, 2, 2)
                mode_tag = (
                    f"[{task.mode}] "
                    if not (respect_mode and active and active.mode in TASK_MODES)
                    else ""
                )
                cb = QCheckBox(f"{mode_tag}{task.title}")
                cb.setChecked(task.status == "done")
                cb.toggled.connect(lambda checked, tid=task.id: self._toggle_task_done(tid, checked))
                row_layout.addWidget(cb, stretch=1)

                star_btn = QPushButton("★" if task.is_anchor else "☆")
                star_btn.setFixedWidth(30)
                star_btn.setToolTip(
                    "Remover como âncora do dia."
                    if task.is_anchor
                    else "Tornar esta tarefa a âncora do dia."
                )
                star_btn.clicked.connect(lambda _c=False, tid=task.id: self._toggle_task_anchor(tid))
                row_layout.addWidget(star_btn)

                self.task_list.setItemWidget(item, row_widget)
                item.setSizeHint(row_widget.sizeHint())

    app = QApplication.instance() or QApplication(sys.argv)
    window = MindshiftWindow()
    window.show()
    return app.exec()
