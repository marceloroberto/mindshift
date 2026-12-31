"""Domain models and constants for Mindshift."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SessionMode = Literal["criacao", "varredura", "reuniao", "buffer"]
TaskMode = Literal["inbox", "criacao", "varredura", "reuniao"]
TaskStatus = Literal["todo", "done"]

SESSION_MODES: tuple[str, ...] = ("criacao", "varredura", "reuniao", "buffer")
TASK_MODES: tuple[str, ...] = ("inbox", "criacao", "varredura", "reuniao")
TASK_STATUSES: tuple[str, ...] = ("todo", "done")

# Countdown durations in seconds. None means free flowtime (count-up).
MODE_DURATIONS: dict[str, int | None] = {
    "criacao": None,
    "varredura": 25 * 60,
    "reuniao": None,
    "buffer": 10 * 60,
}

MODE_LABELS: dict[str, str] = {
    "criacao": "Criação",
    "varredura": "Varredura",
    "reuniao": "Reunião",
    "buffer": "Buffer",
    "inbox": "Inbox",
}

MODE_GUIDE: dict[str, dict[str, str]] = {
    "criacao": {
        "short": "Flowtime livre (sem alarme)",
        "when": "Programar, escrever, planejar aulas ou trabalho que exige foco profundo.",
        "why": "Em vez de um cronômetro te interrompendo no meio do raciocínio, o tempo sobe livre e a lista esconde e-mails e ruído administrativo.",
    },
    "varredura": {
        "short": "Regressivo de 25 min",
        "when": "Responder e-mails, mensagens, resolver pendências e micro-tarefas.",
        "why": "Coloca um limite de 25 min para que tarefas pequenas não engulam o seu dia inteiro.",
    },
    "reuniao": {
        "short": "Pausa com checkpoint",
        "when": "Antes de entrar em uma call, consultoria ou atendimento.",
        "why": "Pausa o foco atual e pede uma frase dizendo onde você parou, facilitando retomar depois sem perder o fio.",
    },
    "buffer": {
        "short": "Respiro de 10 min",
        "when": "Logo depois de uma reunião ou bloco muito cansativo.",
        "why": "Tempo curto para anotar decisões, tomar água e limpar a cabeça antes de trocar de contexto.",
    },
}

IDLE_GUIDE_TEXT = (
    "Escolha acima o tipo de trabalho que vai fazer agora. "
    "A lista ao lado encolhe sozinha para esconder distrações."
)

ANCHOR_HINT_TEXT = "Se só UMA coisa sair hoje, que seja esta. (Visão do dia)"
CHECKPOINT_HINT_TEXT = "Bilhete rápido de onde você parou, para retomar em segundos na volta. (Opcional)"
CAPTURE_HINT_TEXT = "Surgiu uma ideia no meio do foco? Guarde aqui sem sair do modo atual."
TASKS_HINT_TEXT = "A lista encolhe conforme o modo ativo. Clique em ☆ para tornar uma tarefa a âncora do dia."

METHOD_BUTTON_LABEL = "Método Flowtime"
METHOD_DIALOG_TEXT = """O QUE É O MÉTODO FLOWTIME?
A Técnica Flowtime é um método de gestão de tempo flexível criado como alternativa ao Pomodoro tradicional. Em vez de um alarme tocar a cada 25 minutos e quebrar sua concentração no meio de uma boa ideia, você trabalha enquanto estiver fluindo — cronometrando o tempo para cima — e só faz pausa quando sente que precisa.

QUEM CRIOU?
A Técnica Flowtime foi criada por Zoe Read-Bivens (por volta de 2015), após perceber que o Pomodoro rígido atrapalhava tarefas criativas e de raciocínio profundo.
O nome vem do conceito psicológico de "Flow" (estado de fluxo), estudado e batizado pelo psicólogo húngaro-americano Mihaly Csikszentmihalyi — aquele estado em que você está tão envolvido no que faz que o tempo "desaparece".

POR QUE É INTERESSANTE USAR?
• Respeita o seu ritmo: não interrompe o foco quando você finalmente engrenou.
• Ideal para quem não tem rotina fixa: se adapta a blocos curtos ou longos conforme a energia do dia.
• Reduz a ansiedade de relógio: você acompanha o tempo investido sem a pressão de uma contagem regressiva no trabalho criativo.
• Menos fadiga mental: ao separar o trabalho por "modos", o cérebro para de misturar criação profunda com e-mails e reuniões.

COMO O MINDSHIFT APLICA ISSO?
• Criação → Flowtime puro (tempo livre, sem alarme, sem ruído administrativo).
• Varredura → 25 min regressivo (aqui o limite ajuda e-mails a não engolirem o dia).
• Reunião → pausa o foco e guarda um Checkpoint (bilhete de onde você parou).
• Buffer → 10 min para respirar antes de voltar ao foco.
• Captura → guarda ideias na Inbox sem sair do estado de fluxo.
• Âncora do dia (★) → mantém clara a única entrega mínima do dia."""

QUICK_GUIDE_SECTIONS: tuple[tuple[str, str], ...] = (
    ("Criação (Flowtime)", "Quando: trabalho profundo (código, texto, aula).\nPor quê: sem alarme para não quebrar sua concentração."),
    ("Varredura (25 min)", "Quando: e-mails e tarefas administrativas rápidas.\nPor quê: limita o tempo gasto no operacional."),
    ("Reunião", "Quando: calls e consultorias.\nPor quê: pausa o foco e salva onde você parou (checkpoint)."),
    ("Buffer (10 min)", "Quando: logo após uma reunião.\nPor quê: ajuda a mente a fazer a transição sem estresse."),
    ("Capturar → Inbox", "Quando: surgiu uma ideia no meio do foco.\nPor quê: guarda na Inbox sem te tirar do modo atual."),
    ("Checkpoint", "Quando: antes de pausar ou trocar de modo.\nPor quê: uma frase curta economiza minutos na volta."),
    ("Âncora do dia (★)", "Quando: definir a entrega mínima do dia.\nPor quê: se só uma coisa sair hoje, que seja ela."),
)


@dataclass(slots=True)
class Session:
    id: int
    mode: str
    started_at: str
    ended_at: str | None = None
    duration_seconds: int | None = None
    checkpoint_note: str | None = None


@dataclass(slots=True)
class Task:
    id: int
    title: str
    mode: str
    status: str = "todo"
    is_anchor: bool = False
    created_at: str | None = None
    completed_at: str | None = None


@dataclass(slots=True)
class DailyAnchor:
    date: str
    anchor_task: str
    completed: bool = False


@dataclass(slots=True)
class StatusSnapshot:
    active_session: Session | None
    elapsed_seconds: int
    target_seconds: int | None
    remaining_seconds: int | None
    is_overdue: bool
    today_anchor: DailyAnchor | None
    visible_tasks: list[Task]
    last_checkpoint: Session | None


@dataclass(slots=True)
class StartSessionResult:
    session: Session
    paused_session: Session | None = None


@dataclass(slots=True)
class StopSessionResult:
    session: Session
    offer_buffer: bool = False
    last_checkpoint: Session | None = None


@dataclass(slots=True)
class DailySummary:
    date: str
    total_seconds: int
    by_mode: dict[str, int]
    sessions: list[Session]
    completed_tasks: list[Task]
    today_anchor: DailyAnchor | None


REPORT_PERIODS: tuple[str, ...] = ("day", "week", "month", "year", "custom")

REPORT_PERIOD_LABELS: dict[str, str] = {
    "day": "Dia",
    "week": "Semana",
    "month": "Mês",
    "year": "Ano",
    "custom": "Personalizado",
}

MODE_COLORS: dict[str, str] = {
    "criacao": "#3b82f6",
    "varredura": "#f59e0b",
    "reuniao": "#a855f7",
    "buffer": "#10b981",
}


@dataclass(slots=True)
class TimeReport:
    period: str
    start_date: str
    end_date: str
    selected_modes: list[str]
    total_seconds: int
    session_count: int
    by_mode: dict[str, int]
    session_counts_by_mode: dict[str, int]
    by_date: list[tuple[str, dict[str, int], int]]
    sessions: list[Session]
    completed_tasks: list[Task]
