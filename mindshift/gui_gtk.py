"""Native minimalist GTK 3 desktop interface for Mindshift (landscape beginner-friendly layout)."""

from __future__ import annotations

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


CSS = b"""
window,
dialog {
    background-color: #111318;
    color: #e6e9ef;
}
label {
    color: #e6e9ef;
}
label.app-title {
    font-size: 16px;
    font-weight: 700;
    color: #f8fafc;
}
label.mode-badge {
    font-size: 11px;
    font-weight: 700;
    color: #93c5fd;
    background-color: #192234;
    border: 1px solid #2b3d5e;
    border-radius: 6px;
    padding: 3px 8px;
    letter-spacing: 1px;
}
box.card {
    background-color: #151922;
    border: 1px solid #252c3b;
    border-radius: 10px;
    padding: 12px;
}
box.anchor-card {
    background-color: #1b1a14;
    border: 1px solid #443b1e;
    border-radius: 10px;
    padding: 12px;
}
label.card-title {
    font-size: 12px;
    font-weight: 700;
    color: #cbd5e1;
    letter-spacing: 0.4px;
}
label.anchor-title {
    font-size: 12px;
    font-weight: 700;
    color: #fde68a;
    letter-spacing: 0.4px;
}
label.hint {
    color: #94a3b8;
    font-size: 11px;
}
label.timer {
    font-size: 46px;
    font-weight: 700;
    color: #f8fafc;
}
label.timer-idle {
    font-size: 46px;
    font-weight: 700;
    color: #64748b;
}
label.timer-overdue {
    font-size: 46px;
    font-weight: 700;
    color: #fb7185;
}
label.anchor {
    color: #fef3c7;
    font-size: 13px;
    font-weight: 600;
}
label.checkpoint-saved {
    background-color: #11151d;
    border: 1px solid #273145;
    border-radius: 8px;
    padding: 8px 10px;
    color: #bfdbfe;
    font-size: 12px;
}
label.guide-card {
    background-color: #121722;
    border: 1px solid #243047;
    border-radius: 8px;
    padding: 9px 10px;
    color: #cbd5e1;
    font-size: 12px;
}
label.guide-panel {
    background-color: #131722;
    border: 1px solid #2a344a;
    border-radius: 10px;
    padding: 12px;
    color: #cbd5e1;
    font-size: 12px;
}
button,
button.toggle,
togglebutton {
    background-image: none;
    background-color: #1c212c;
    border: 1px solid #2b3344;
    border-radius: 8px;
    padding: 6px 10px;
    color: #e2e8f0;
    text-shadow: none;
    box-shadow: none;
}
button label,
button.toggle label,
togglebutton label {
    color: #e2e8f0;
}
button:hover,
button.toggle:hover,
togglebutton:hover {
    background-image: none;
    background-color: #252c3b;
    border-color: #3b465c;
    color: #f8fafc;
}
button:hover label,
button.toggle:hover label,
togglebutton:hover label {
    color: #f8fafc;
}
button:active,
button:checked,
button:checked:hover,
button:checked:focus,
button:checked:active,
button.toggle:active,
button.toggle:checked,
button.toggle:checked:hover,
button.toggle:checked:focus,
button.toggle:checked:active,
togglebutton:active,
togglebutton:checked,
togglebutton:checked:hover,
togglebutton:checked:focus,
togglebutton:checked:active {
    background-image: none;
    background-color: #2563eb;
    border-color: #60a5fa;
    color: #ffffff;
    text-shadow: none;
    box-shadow: none;
}
button:active label,
button:checked label,
button:checked:hover label,
button:checked:focus label,
button:checked:active label,
button.toggle:checked label,
togglebutton:active label,
togglebutton:checked label {
    color: #ffffff;
}
button.stop-btn {
    background-image: none;
    background-color: #2a1c21;
    border-color: #4c2732;
    color: #fda4af;
}
button.stop-btn label {
    color: #fda4af;
}
button.stop-btn:hover {
    background-image: none;
    background-color: #3b232b;
    border-color: #6b3342;
}
button.stop-btn:disabled {
    background-image: none;
    background-color: #1a1c24;
    border-color: #252936;
    color: #4b5563;
}
button.stop-btn:disabled label {
    color: #4b5563;
}
button.anchor-btn {
    background-image: none;
    background-color: #2b2617;
    border-color: #544720;
    color: #fde68a;
    padding: 4px 10px;
    font-size: 12px;
}
button.anchor-btn label {
    color: #fde68a;
}
button.anchor-btn:hover {
    background-image: none;
    background-color: #3b341f;
    border-color: #78652d;
}
button.star-btn {
    background-image: none;
    background-color: transparent;
    border: 1px solid transparent;
    padding: 2px 6px;
    color: #64748b;
}
button.star-btn label {
    color: #64748b;
}
button.star-btn:hover {
    background-image: none;
    background-color: #1e2330;
    border-color: #2e374a;
}
button.star-active {
    background-image: none;
    background-color: transparent;
    border: 1px solid transparent;
    padding: 2px 6px;
    color: #fbbf24;
}
button.star-active label {
    color: #fbbf24;
}
checkbutton label {
    color: #e6e9ef;
}
entry {
    background-image: none;
    background-color: #10131a;
    border: 1px solid #2a3142;
    border-radius: 8px;
    padding: 6px 10px;
    color: #f1f5f9;
}
entry:focus {
    border-color: #3b82f6;
}
list {
    background-color: #10131a;
    border: 1px solid #222836;
    border-radius: 8px;
}
row {
    background-color: #10131a;
    padding: 3px 6px;
}
row:hover {
    background-color: #1c2230;
}
menu,
combobox window menu {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
}
menu menuitem,
menu menuitem label,
menuitem,
menuitem label,
combobox window menu menuitem,
combobox window menu menuitem label {
    color: #000000;
}
menu menuitem:hover,
menuitem:hover,
combobox window menu menuitem:hover {
    background-color: #dbeafe;
    color: #000000;
}
menu menuitem:hover label,
menuitem:hover label,
combobox window menu menuitem:hover label {
    color: #000000;
}
"""


def launch_gtk_gui(*, data_dir: Path | None = None, notifications: bool = True) -> int:
    """Launch the minimalist landscape GTK 3 window connected to MindshiftService."""
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    service = MindshiftService(data_dir=data_dir, notifications=notifications)

    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    screen = Gdk.Screen.get_default()
    if screen is not None:
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    class MindshiftGtkWindow(Gtk.Window):
        def __init__(self) -> None:
            super().__init__(title="Mindshift")
            self.set_default_size(940, 560)
            self.set_border_width(14)

            self._quitting = False
            self._tray_hint_shown = False
            self._tray_indicator = None
            self._status_icon = None
            self._tray_available = False

            self.connect("window-state-event", self._on_window_state_event)
            self.connect("destroy", self._on_destroy)

            self._notified_session_ids: set[int] = set()
            self._updating_mode_buttons = False
            self._updating_anchor_check = False

            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            self.add(root)

            # Top header bar
            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            app_title = Gtk.Label(label="Mindshift")
            app_title.get_style_context().add_class("app-title")
            header.pack_start(app_title, False, False, 0)

            self.mode_badge = Gtk.Label(label="LIVRE")
            self.mode_badge.get_style_context().add_class("mode-badge")
            header.pack_start(self.mode_badge, False, False, 0)

            self.pin_btn = Gtk.ToggleButton(label="Manter tela no topo")
            self.pin_btn.set_tooltip_text(
                "Mantém o Mindshift sempre visível por cima de outras janelas."
            )
            self.pin_btn.connect("toggled", self._on_pin_toggled)
            header.pack_end(self.pin_btn, False, False, 0)

            self.help_btn = Gtk.ToggleButton(label="Guia rápido")
            self.help_btn.set_tooltip_text(
                "Mostrar/ocultar o resumo completo de quando e por que usar cada recurso."
            )
            self.help_btn.connect("toggled", self._on_help_toggled)
            header.pack_end(self.help_btn, False, False, 0)

            self.method_btn = Gtk.Button(label=METHOD_BUTTON_LABEL)
            self.method_btn.set_tooltip_text(
                "Saiba o que é o método Flowtime, quem criou e por que ele funciona."
            )
            self.method_btn.connect("clicked", self._on_method_clicked)
            header.pack_end(self.method_btn, False, False, 0)
            root.pack_start(header, False, False, 0)

            # Optional full quick-guide drawer
            guide_lines = [f"• {title}: {desc.replace(chr(10), '  |  ')}" for title, desc in QUICK_GUIDE_SECTIONS]
            self.guide_panel = Gtk.Label(label="\n".join(guide_lines))
            self.guide_panel.set_xalign(0.0)
            self.guide_panel.set_line_wrap(True)
            self.guide_panel.set_no_show_all(True)
            self.guide_panel.get_style_context().add_class("guide-panel")
            root.pack_start(self.guide_panel, False, False, 0)

            # Main 2-column landscape layout
            columns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            root.pack_start(columns, True, True, 0)

            # ==========================================================
            # LEFT COLUMN: Anchor + Timer/Modes + Checkpoint
            # ==========================================================
            left_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            left_col.set_size_request(460, -1)
            columns.pack_start(left_col, True, True, 0)

            # Card 1: Daily Anchor
            anchor_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            anchor_card.get_style_context().add_class("anchor-card")

            anchor_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            anchor_title = Gtk.Label(label="★ ÂNCORA DO DIA")
            anchor_title.set_xalign(0.0)
            anchor_title.get_style_context().add_class("anchor-title")
            anchor_top.pack_start(anchor_title, True, True, 0)

            self.anchor_btn = Gtk.Button(label="Definir")
            self.anchor_btn.get_style_context().add_class("anchor-btn")
            self.anchor_btn.set_tooltip_text(
                "Define a única entrega mínima do dia."
            )
            self.anchor_btn.connect("clicked", self._on_define_anchor_clicked)
            anchor_top.pack_end(self.anchor_btn, False, False, 0)
            anchor_card.pack_start(anchor_top, False, False, 0)

            anchor_hint = Gtk.Label(label=ANCHOR_HINT_TEXT)
            anchor_hint.set_xalign(0.0)
            anchor_hint.set_line_wrap(True)
            anchor_hint.get_style_context().add_class("hint")
            anchor_card.pack_start(anchor_hint, False, False, 0)

            anchor_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self.anchor_check = Gtk.CheckButton()
            self.anchor_check.set_tooltip_text("Marcar a âncora do dia como concluída.")
            self.anchor_check.connect("toggled", self._on_anchor_toggled)
            anchor_row.pack_start(self.anchor_check, False, False, 0)

            self.anchor_label = Gtk.Label(label="Nenhuma âncora definida ainda.")
            self.anchor_label.set_xalign(0.0)
            self.anchor_label.set_line_wrap(True)
            self.anchor_label.get_style_context().add_class("anchor")
            anchor_row.pack_start(self.anchor_label, True, True, 0)
            anchor_card.pack_start(anchor_row, False, False, 0)
            left_col.pack_start(anchor_card, False, False, 0)

            # Card 2: Timer & Modes
            timer_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            timer_card.get_style_context().add_class("card")

            timer_title = Gtk.Label(label="MODO ATUAL")
            timer_title.set_xalign(0.0)
            timer_title.get_style_context().add_class("card-title")
            timer_card.pack_start(timer_title, False, False, 0)

            self.timer_label = Gtk.Label(label="00:00")
            self.timer_label.get_style_context().add_class("timer-idle")
            timer_card.pack_start(self.timer_label, False, False, 0)

            modes_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            modes_row.set_homogeneous(True)
            self.mode_buttons: dict[str, Gtk.ToggleButton] = {}
            for mode in ("criacao", "varredura", "reuniao", "buffer"):
                guide = MODE_GUIDE[mode]
                btn = Gtk.ToggleButton(label=MODE_LABELS[mode])
                btn.set_tooltip_text(
                    f"{MODE_LABELS[mode]} — {guide['short']}\n"
                    f"Quando usar: {guide['when']}\n"
                    f"Por quê: {guide['why']}"
                )
                btn.connect("clicked", self._on_mode_clicked, mode)
                modes_row.pack_start(btn, True, True, 0)
                self.mode_buttons[mode] = btn
            timer_card.pack_start(modes_row, False, False, 0)

            self.guide_card = Gtk.Label(label=IDLE_GUIDE_TEXT)
            self.guide_card.set_xalign(0.0)
            self.guide_card.set_line_wrap(True)
            self.guide_card.get_style_context().add_class("guide-card")
            timer_card.pack_start(self.guide_card, False, False, 0)
            left_col.pack_start(timer_card, True, True, 0)

            # Card 3: Checkpoint
            cp_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            cp_card.get_style_context().add_class("card")

            cp_title = Gtk.Label(label="CHECKPOINT (MARCADOR DE ONDE PAREI)")
            cp_title.set_xalign(0.0)
            cp_title.get_style_context().add_class("card-title")
            cp_card.pack_start(cp_title, False, False, 0)

            cp_hint = Gtk.Label(label=CHECKPOINT_HINT_TEXT)
            cp_hint.set_xalign(0.0)
            cp_hint.set_line_wrap(True)
            cp_hint.get_style_context().add_class("hint")
            cp_card.pack_start(cp_hint, False, False, 0)

            self.checkpoint_label = Gtk.Label(label="Nenhum checkpoint salvo ainda.")
            self.checkpoint_label.set_xalign(0.0)
            self.checkpoint_label.set_line_wrap(True)
            self.checkpoint_label.get_style_context().add_class("checkpoint-saved")
            cp_card.pack_start(self.checkpoint_label, False, False, 0)

            ctrl_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self.checkpoint_entry = Gtk.Entry()
            self.checkpoint_entry.set_placeholder_text("Ex.: Parei na tela de login, falta validar...")
            self.checkpoint_entry.connect("activate", self._on_save_checkpoint)
            ctrl_row.pack_start(self.checkpoint_entry, True, True, 0)

            self.save_cp_btn = Gtk.Button(label="Salvar")
            self.save_cp_btn.set_tooltip_text("Salva o bilhete na sessão atual sem encerrá-la.")
            self.save_cp_btn.connect("clicked", self._on_save_checkpoint)
            ctrl_row.pack_start(self.save_cp_btn, False, False, 0)

            self.stop_btn = Gtk.Button(label="Encerrar")
            self.stop_btn.set_tooltip_text(
                "Finaliza a sessão atual e guarda o bilhete acima para a sua volta."
            )
            self.stop_btn.get_style_context().add_class("stop-btn")
            self.stop_btn.connect("clicked", self._on_stop_clicked)
            ctrl_row.pack_start(self.stop_btn, False, False, 0)
            cp_card.pack_start(ctrl_row, False, False, 0)
            left_col.pack_start(cp_card, False, False, 0)

            # ==========================================================
            # RIGHT COLUMN: Quick Capture + Mode-scoped Tasks
            # ==========================================================
            right_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            right_col.set_size_request(400, -1)
            columns.pack_start(right_col, True, True, 0)

            # Card 4: Quick Capture -> Inbox
            cap_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            cap_card.get_style_context().add_class("card")

            cap_title = Gtk.Label(label="CAPTURA RÁPIDA → INBOX")
            cap_title.set_xalign(0.0)
            cap_title.get_style_context().add_class("card-title")
            cap_card.pack_start(cap_title, False, False, 0)

            cap_hint = Gtk.Label(label=CAPTURE_HINT_TEXT)
            cap_hint.set_xalign(0.0)
            cap_hint.set_line_wrap(True)
            cap_hint.get_style_context().add_class("hint")
            cap_card.pack_start(cap_hint, False, False, 0)

            cap_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self.capture_entry = Gtk.Entry()
            self.capture_entry.set_placeholder_text("Digite uma ideia e aperte Enter...")
            self.capture_entry.connect("activate", self._on_capture)
            cap_row.pack_start(self.capture_entry, True, True, 0)

            cap_btn = Gtk.Button(label="Capturar")
            cap_btn.set_tooltip_text("Salva direto na Inbox sem sair do modo atual.")
            cap_btn.connect("clicked", self._on_capture)
            cap_row.pack_start(cap_btn, False, False, 0)
            cap_card.pack_start(cap_row, False, False, 0)
            right_col.pack_start(cap_card, False, False, 0)

            # Card 5: Mode-scoped Tasks
            tasks_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            tasks_card.get_style_context().add_class("card")

            list_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self.list_title = Gtk.Label(label="TAREFAS")
            self.list_title.get_style_context().add_class("card-title")
            list_header.pack_start(self.list_title, False, False, 0)

            self.show_all_check = Gtk.CheckButton(label="Ver todos os modos")
            self.show_all_check.connect("toggled", lambda _b: self._refresh_tasks())
            list_header.pack_end(self.show_all_check, False, False, 0)
            tasks_card.pack_start(list_header, False, False, 0)

            tasks_hint = Gtk.Label(label=TASKS_HINT_TEXT)
            tasks_hint.set_xalign(0.0)
            tasks_hint.set_line_wrap(True)
            tasks_hint.get_style_context().add_class("hint")
            tasks_card.pack_start(tasks_hint, False, False, 0)

            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            self.task_listbox = Gtk.ListBox()
            self.task_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
            scrolled.add(self.task_listbox)
            tasks_card.pack_start(scrolled, True, True, 0)

            add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self.task_entry = Gtk.Entry()
            self.task_entry.set_placeholder_text("Nova tarefa...")
            self.task_entry.connect("activate", self._on_add_task)
            add_row.pack_start(self.task_entry, True, True, 0)

            self.task_mode_combo = Gtk.ComboBoxText()
            for mode in TASK_MODES:
                self.task_mode_combo.append(mode, MODE_LABELS[mode])
            self.task_mode_combo.set_active_id("criacao")
            add_row.pack_start(self.task_mode_combo, False, False, 0)

            add_btn = Gtk.Button(label="+")
            add_btn.set_tooltip_text("Adicionar tarefa no modo selecionado.")
            add_btn.connect("clicked", self._on_add_task)
            add_row.pack_start(add_btn, False, False, 0)
            tasks_card.pack_start(add_row, False, False, 0)
            right_col.pack_start(tasks_card, True, True, 0)

            self._setup_tray()
            self._refresh_all()
            GLib.timeout_add_seconds(1, self._tick)

        # --------------------------------------------------------------
        # System Tray & Close-to-Tray
        # --------------------------------------------------------------

        def _build_tray_menu(self) -> Gtk.Menu:
            menu = Gtk.Menu()

            item_show = Gtk.MenuItem(label="Mostrar Mindshift")
            item_show.connect("activate", lambda _w: self._show_window())
            menu.append(item_show)

            menu.append(Gtk.SeparatorMenuItem())

            for mode in ("criacao", "varredura", "reuniao", "buffer"):
                item = Gtk.MenuItem(label=f"Iniciar {MODE_LABELS[mode]}")
                item.connect("activate", lambda _w, m=mode: self._start_mode_from_tray(m))
                menu.append(item)

            item_stop = Gtk.MenuItem(label="Encerrar sessão")
            item_stop.connect("activate", lambda _w: self._on_stop_clicked(self.stop_btn))
            menu.append(item_stop)

            menu.append(Gtk.SeparatorMenuItem())

            item_quit = Gtk.MenuItem(label="Sair")
            item_quit.connect("activate", lambda _w: self._quit_app())
            menu.append(item_quit)

            menu.show_all()
            return menu

        def _setup_tray(self) -> None:
            menu = self._build_tray_menu()
            try:
                gi.require_version("AyatanaAppIndicator3", "0.1")
                from gi.repository import AyatanaAppIndicator3

                ind = AyatanaAppIndicator3.Indicator.new(
                    "mindshift",
                    "appointment-soon",
                    AyatanaAppIndicator3.IndicatorCategory.APPLICATION_STATUS,
                )
                ind.set_status(AyatanaAppIndicator3.IndicatorStatus.ACTIVE)
                ind.set_title("Mindshift")
                ind.set_menu(menu)
                self._tray_indicator = ind
                self._tray_available = True
                return
            except (ValueError, ImportError):
                pass

            try:
                icon = Gtk.StatusIcon()
                icon.set_from_icon_name("appointment-soon")
                icon.set_tooltip_text("Mindshift")
                icon.connect("activate", lambda _i: self._toggle_window())
                icon.connect(
                    "popup-menu",
                    lambda _i, button, time: menu.popup(
                        None, None, None, None, button, time
                    ),
                )
                icon.set_visible(True)
                self._status_icon = icon
                self._tray_available = True
            except Exception:
                self._tray_available = False

        def _show_window(self) -> None:
            self.deiconify()
            self.show_all()
            if not self.help_btn.get_active():
                self.guide_panel.hide()
            self.present()

        def _toggle_window(self) -> None:
            if self.get_visible() and not (
                self.get_window() and (self.get_window().get_state() & Gdk.WindowState.ICONIFIED)
            ):
                self.hide()
            else:
                self._show_window()

        def _start_mode_from_tray(self, mode: str) -> None:
            if mode == "reuniao" and service.get_active_session():
                self._show_window()
            self._start_mode(mode)

        def _hide_to_tray(self) -> bool:
            self.hide()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                notify(
                    "Mindshift continua ativo",
                    "Minimizado para a bandeja do sistema. Clique no ícone para reabrir.",
                    timeout_ms=4000,
                    enabled=notifications,
                )
            return False

        def _on_window_state_event(
            self, _widget: Gtk.Widget, event: Gdk.EventWindowState
        ) -> bool:
            if (
                not self._quitting
                and self._tray_available
                and (event.changed_mask & Gdk.WindowState.ICONIFIED)
                and (event.new_window_state & Gdk.WindowState.ICONIFIED)
            ):
                GLib.idle_add(self._hide_to_tray)
            return False

        def _on_destroy(self, _widget: Gtk.Widget) -> None:
            Gtk.main_quit()

        def _quit_app(self) -> None:
            self._quitting = True
            self.destroy()
            Gtk.main_quit()

        # --------------------------------------------------------------
        # UI Callbacks
        # --------------------------------------------------------------

        def _on_pin_toggled(self, btn: Gtk.ToggleButton) -> None:
            self.set_keep_above(btn.get_active())

        def _on_help_toggled(self, btn: Gtk.ToggleButton) -> None:
            if btn.get_active():
                self.guide_panel.show()
            else:
                self.guide_panel.hide()

        def _on_method_clicked(self, _btn: Gtk.Button) -> None:
            dialog = Gtk.Dialog(
                title=METHOD_BUTTON_LABEL,
                transient_for=self,
                flags=Gtk.DialogFlags.MODAL,
            )
            dialog.add_button("Fechar", Gtk.ResponseType.CLOSE)
            dialog.set_default_size(560, 440)
            area = dialog.get_content_area()
            area.set_border_width(14)
            area.set_spacing(10)

            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            label = Gtk.Label(label=METHOD_DIALOG_TEXT)
            label.set_xalign(0.0)
            label.set_yalign(0.0)
            label.set_line_wrap(True)
            label.set_selectable(True)
            label.get_style_context().add_class("guide-panel")
            scrolled.add(label)
            area.pack_start(scrolled, True, True, 0)

            dialog.show_all()
            dialog.run()
            dialog.destroy()

        def _ask_text(self, title: str, prompt: str, initial: str = "") -> str | None:
            dialog = Gtk.Dialog(
                title=title,
                transient_for=self,
                flags=Gtk.DialogFlags.MODAL,
            )
            dialog.add_buttons(
                Gtk.STOCK_CANCEL,
                Gtk.ResponseType.CANCEL,
                Gtk.STOCK_OK,
                Gtk.ResponseType.OK,
            )
            dialog.set_default_response(Gtk.ResponseType.OK)
            box = dialog.get_content_area()
            box.set_spacing(8)
            box.set_border_width(12)
            label = Gtk.Label(label=prompt)
            label.set_xalign(0.0)
            label.set_line_wrap(True)
            entry = Gtk.Entry()
            entry.set_text(initial)
            entry.set_activates_default(True)
            box.add(label)
            box.add(entry)
            dialog.show_all()

            response = dialog.run()
            text = entry.get_text().strip()
            dialog.destroy()
            if response != Gtk.ResponseType.OK:
                return None
            return text

        def _on_define_anchor_clicked(self, _btn: Gtk.Button) -> None:
            current = service.get_daily_anchor()
            initial = current.anchor_task if current else ""
            text = self._ask_text(
                "Âncora do dia",
                "Se você só conseguir concluir UMA coisa hoje, qual faz o dia valer a pena?",
                initial=initial,
            )
            if text:
                service.set_daily_anchor(text, completed=False)
                self._refresh_all()

        def _on_anchor_toggled(self, cb: Gtk.CheckButton) -> None:
            if self._updating_anchor_check:
                return
            current = service.get_daily_anchor()
            if not current:
                self._updating_anchor_check = True
                cb.set_active(False)
                self._updating_anchor_check = False
                return
            service.complete_daily_anchor(completed=cb.get_active())
            self._refresh_all()

        def _on_mode_clicked(self, _btn: Gtk.ToggleButton, mode: str) -> None:
            if self._updating_mode_buttons:
                return
            self._start_mode(mode)

        def _start_mode(self, mode: str) -> None:
            note = self.checkpoint_entry.get_text().strip() or None
            active = service.get_active_session()
            if mode == "reuniao" and active and active.mode != "reuniao" and not note:
                prompted = self._ask_text(
                    "Checkpoint antes da reunião",
                    f"Onde você parou em {MODE_LABELS.get(active.mode, active.mode)}? (Deixe um bilhete rápido para retomar depois.)",
                )
                if prompted is None:
                    self._refresh_all()
                    return
                note = prompted or None

            service.start_session(mode, note=note)
            self.checkpoint_entry.set_text("")
            self._refresh_all()

        def _on_save_checkpoint(self, _widget: Gtk.Widget) -> None:
            note = self.checkpoint_entry.get_text().strip()
            if not note:
                return
            if service.get_active_session():
                service.update_active_checkpoint(note)
                self.checkpoint_entry.set_text("")
                self._refresh_all()

        def _on_stop_clicked(self, _btn: Gtk.Button) -> None:
            if not service.get_active_session():
                return
            note = self.checkpoint_entry.get_text().strip() or None
            res = service.stop_session(note=note)
            self.checkpoint_entry.set_text("")
            self._refresh_all()

            if res.offer_buffer:
                msg = "Deseja iniciar um buffer de 10 minutos para respirar antes de retomar o foco?"
                if res.last_checkpoint:
                    cp = res.last_checkpoint
                    msg += (
                        f"\n\nSeu último checkpoint ({MODE_LABELS.get(cp.mode, cp.mode)}):\n"
                        f"“{cp.checkpoint_note}”"
                    )
                dialog = Gtk.MessageDialog(
                    transient_for=self,
                    flags=Gtk.DialogFlags.MODAL,
                    message_type=Gtk.MessageType.QUESTION,
                    buttons=Gtk.ButtonsType.YES_NO,
                    text="Reunião encerrada",
                )
                dialog.format_secondary_text(msg)
                response = dialog.run()
                dialog.destroy()
                if response == Gtk.ResponseType.YES:
                    service.start_session("buffer")
                    self._refresh_all()

        def _on_capture(self, _widget: Gtk.Widget) -> None:
            text = self.capture_entry.get_text().strip()
            if not text:
                return
            service.capture(text)
            self.capture_entry.set_text("")
            self._refresh_tasks()

        def _on_add_task(self, _widget: Gtk.Widget) -> None:
            title = self.task_entry.get_text().strip()
            if not title:
                return
            mode = self.task_mode_combo.get_active_id() or "inbox"
            service.add_task(title, mode=mode)
            self.task_entry.set_text("")
            self._refresh_tasks()

        def _on_task_toggled(self, cb: Gtk.CheckButton, task_id: int) -> None:
            service.set_task_status(task_id, cb.get_active())
            self._refresh_all()

        def _on_task_anchor_clicked(self, _btn: Gtk.Button, task_id: int) -> None:
            service.toggle_task_anchor(task_id)
            self._refresh_all()

        def _refresh_all(self) -> None:
            self._tick()
            self._refresh_tasks()

        def _tick(self) -> bool:
            snap = service.get_status()
            active = snap.active_session

            self._updating_anchor_check = True
            if snap.today_anchor:
                self.anchor_check.set_sensitive(True)
                self.anchor_check.set_active(snap.today_anchor.completed)
                status = " (concluída ✓)" if snap.today_anchor.completed else ""
                self.anchor_label.set_text(f"{snap.today_anchor.anchor_task}{status}")
                self.anchor_btn.set_label("Editar")
            else:
                self.anchor_check.set_sensitive(False)
                self.anchor_check.set_active(False)
                self.anchor_label.set_text("Nenhuma âncora definida ainda.")
                self.anchor_btn.set_label("Definir")
            self._updating_anchor_check = False

            self._updating_mode_buttons = True
            for mode, btn in self.mode_buttons.items():
                btn.set_active(bool(active and active.mode == mode))
            self._updating_mode_buttons = False

            self.stop_btn.set_sensitive(active is not None)
            self.save_cp_btn.set_sensitive(active is not None)

            ctx = self.timer_label.get_style_context()
            ctx.remove_class("timer")
            ctx.remove_class("timer-idle")
            ctx.remove_class("timer-overdue")

            if active:
                label = MODE_LABELS.get(active.mode, active.mode)
                self.mode_badge.set_text(label.upper())
                guide = MODE_GUIDE.get(active.mode)
                if guide:
                    self.guide_card.set_text(
                        f"{label} ({guide['short']})\n"
                        f"Quando usar: {guide['when']}\n"
                        f"Por quê: {guide['why']}"
                    )
                if snap.remaining_seconds is not None:
                    prefix = "-" if snap.is_overdue else ""
                    clock = f"{prefix}{format_duration(abs(snap.remaining_seconds))}"
                    self.timer_label.set_text(clock)
                    ctx.add_class("timer-overdue" if snap.is_overdue else "timer")
                    if snap.is_overdue and active.id not in self._notified_session_ids:
                        self._notified_session_ids.add(active.id)
                        service.notify_timer_finished(active.mode)
                else:
                    clock = format_duration(snap.elapsed_seconds)
                    self.timer_label.set_text(clock)
                    ctx.add_class("timer")

                if active.checkpoint_note:
                    self.checkpoint_label.set_text(f"Nesta sessão: “{active.checkpoint_note}”")
                elif snap.last_checkpoint:
                    lc = snap.last_checkpoint
                    self.checkpoint_label.set_text(
                        f"Onde você parou ({MODE_LABELS.get(lc.mode, lc.mode)}): “{lc.checkpoint_note}”"
                    )
                else:
                    self.checkpoint_label.set_text(
                        "Nenhum checkpoint salvo ainda. Escreva abaixo antes de parar."
                    )

                if self._tray_indicator is not None:
                    self._tray_indicator.set_title(f"Mindshift · {label} {clock}")
                if self._status_icon is not None:
                    self._status_icon.set_tooltip_text(f"Mindshift · {label} {clock}")
            else:
                self.mode_badge.set_text("LIVRE")
                self.timer_label.set_text("00:00")
                self.guide_card.set_text(IDLE_GUIDE_TEXT)
                ctx.add_class("timer-idle")
                if snap.last_checkpoint:
                    lc = snap.last_checkpoint
                    self.checkpoint_label.set_text(
                        f"Último checkpoint ({MODE_LABELS.get(lc.mode, lc.mode)}): “{lc.checkpoint_note}”"
                    )
                else:
                    self.checkpoint_label.set_text(
                        "Nenhum checkpoint salvo ainda. Ele guarda onde você parou para voltar fácil."
                    )
                if self._tray_indicator is not None:
                    self._tray_indicator.set_title("Mindshift · Livre")
                if self._status_icon is not None:
                    self._status_icon.set_tooltip_text("Mindshift · Livre")
            return True

        def _refresh_tasks(self) -> None:
            for child in self.task_listbox.get_children():
                self.task_listbox.remove(child)

            active = service.get_active_session()
            respect_mode = not self.show_all_check.get_active()
            tasks = service.list_tasks(status="todo", respect_active_mode=respect_mode)

            if respect_mode and active and active.mode in TASK_MODES:
                self.list_title.set_text(f"TAREFAS · {MODE_LABELS[active.mode].upper()}")
                if not self.task_entry.has_focus():
                    self.task_mode_combo.set_active_id(active.mode)
            else:
                self.list_title.set_text("TAREFAS · TODOS OS MODOS")

            if not tasks:
                empty = Gtk.Label(label="Nenhuma tarefa pendente neste contexto.")
                empty.set_xalign(0.0)
                empty.set_margin_top(10)
                empty.set_margin_bottom(10)
                empty.set_margin_start(8)
                empty.get_style_context().add_class("hint")
                self.task_listbox.add(empty)
            else:
                for task in tasks:
                    row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    mode_tag = (
                        f"[{task.mode}] "
                        if not (respect_mode and active and active.mode in TASK_MODES)
                        else ""
                    )
                    cb = Gtk.CheckButton(label=f"{mode_tag}{task.title}")
                    cb.set_active(task.status == "done")
                    cb.connect("toggled", self._on_task_toggled, task.id)
                    row_box.pack_start(cb, True, True, 0)

                    star_btn = Gtk.Button(label="★" if task.is_anchor else "☆")
                    star_btn.get_style_context().add_class(
                        "star-active" if task.is_anchor else "star-btn"
                    )
                    star_btn.set_tooltip_text(
                        "Remover como âncora do dia."
                        if task.is_anchor
                        else "Tornar esta tarefa a âncora do dia."
                    )
                    star_btn.connect("clicked", self._on_task_anchor_clicked, task.id)
                    row_box.pack_end(star_btn, False, False, 0)

                    self.task_listbox.add(row_box)

            self.task_listbox.show_all()

    win = MindshiftGtkWindow()
    win.show_all()
    if not win.help_btn.get_active():
        win.guide_panel.hide()
    Gtk.main()
    return 0
