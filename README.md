# Mindshift

Produtividade por **modos mentais** para Linux — feita para quem não tem rotina fixa e alterna entre contextos muito diferentes (programação/vibecoding com IA, planos de aula, e-mails e reuniões/consultorias).

Inspirado na **Técnica Flowtime** (criada por **Zoe Read-Bivens** como alternativa flexível ao Pomodoro tradicional) e no conceito de *Flow* (estado de fluxo) estudado por **Mihaly Csikszentmihalyi**.

---

## Como funciona

Em vez de um Pomodoro rígido que toca no meio da sua melhor ideia, o Mindshift organiza seu dia em **modos mentais**:

| Modo | Comportamento | Quando usar | Por quê |
| --- | --- | --- | --- |
| **Criação** (`criacao`) | Flowtime (cronômetro livre, sem alarme) | Programar, escrever, planejar aulas ou foco profundo | Não interrompe seu raciocínio; esconde o ruído administrativo |
| **Varredura** (`varredura`) | Timer regressivo de **25 min** | E-mails, mensagens, boletos e micro-tarefas | Limita o operacional para não engolir o dia |
| **Reunião** (`reuniao`) | Pausa o foco atual com **checkpoint** | Calls, aulas e consultorias | Salva onde você parou para retomar sem perder o fio |
| **Buffer** (`buffer`) | Timer regressivo de **10 min** | Logo após uma reunião ou bloco intenso | Transição mental antes de voltar ao foco |
| **Captura** (`captura`) | Entrada rápida direto para a Inbox | Surgiu uma ideia no meio do foco | Guarda a ideia sem sair do modo atual |

### Regra de Ouro da To-Do List
Sem subtarefas, prioridades P1–P4, prazos complexos ou cores customizáveis. Cada tarefa tem apenas:
- **Título**
- **Modo** (`inbox`, `criacao`, `varredura`, `reuniao`)
- **Checkbox** (`todo` / `done`)
- **Estrela opcional (`is_anchor`)** — a entrega mínima do dia

A lista **encolhe conforme o modo ativo**: em `varredura`, mostra só tarefas de `varredura`; em `criacao`, esconde o ruído administrativo.

### Dois conceitos-chave na interface
- **★ Âncora do dia:** *"Se só UMA coisa sair hoje, que seja esta."* Fica destacada no topo e pode ser definida pelo botão **Definir / Editar** ou clicando na estrela **`☆`** ao lado de uma tarefa.
- **Checkpoint:** bilhete rápido de onde você parou em uma sessão específica (ex.: *"Parei na tela de login, falta validar o token"*). Fica salvo no banco, espelhado em `context_stack.md` e exibido de volta na tela quando você retorna.

---

## Interface Desktop Minimalista

Layout horizontal (**deitado**, 2 colunas) pensado para que qualquer pessoa entenda como usar logo de cara:

- **Coluna esquerda:** Âncora do dia, relógio + botões de modo com explicação ao vivo, e card de Checkpoint com **Salvar** e **Encerrar**.
- **Coluna direita:** Captura rápida → Inbox e lista de tarefas orientada ao modo ativo (com checkbox, estrela `☆/★` e filtros **Concluídas** e **Todos os modos**).
- **Topo:** botão **Relatório** (tempo trabalhado por área com filtros flexíveis), **Método Flowtime** (explica a metodologia e quem criou), **Guia rápido** (resumo expansível) e **Manter tela no topo** (*always-on-top*).
- **Troca automática de fluxos:** ao mudar de um modo para outro (inclusive para **Reunião**), o Mindshift encerra e salva automaticamente o horário e a duração do relógio anterior, sem abrir janelas pedindo onde/quando você parou.
- **Comportamento de janela:**
  - **`X` (Fechar):** encerra o programa.
  - **Minimizar (`_`):** envia para a **bandeja do sistema** com o timer continuando ativo.

O comando `mindshift gui` usa **PySide6** se estiver instalado; caso contrário, abre automaticamente a interface nativa em **GTK 3** (sem precisar instalar pacotes Python extras na maioria das distribuições Linux).

---

## Relatório de tempo trabalhado por área

Clique no botão **Relatório** no topo da janela (ou use `mindshift report` no terminal) para acompanhar onde o seu tempo foi investido:

- **Períodos:** **Dia**, **Semana**, **Mês**, **Ano** e **Personalizado** (com campos **De:** e **Até:** no formato `YYYY-MM-DD`).
- **Navegação rápida:** botões **◀**, **Hoje** e **▶** para avançar ou retroceder no período escolhido.
- **Filtro por área:** checkboxes para **Criação**, **Varredura**, **Reunião** e **Buffer** (com atalhos **Todas** e **Limpar**).
- **Visualização e exportação:** cards de resumo (**Tempo Total**, **Sessões**, **Área Principal**, **Tarefas Concluídas**), barras coloridas com percentual por área, lista detalhada das sessões e botão **Exportar CSV**.

---

## Persistência local híbrida

Tudo é salvo localmente em `~/.local/share/mindshift/` (ou `$XDG_DATA_HOME/mindshift/`), permanecendo disponível mesmo após reiniciar o computador até que você conclua cada tarefa:

- `state.db` — SQLite (modo WAL + `synchronous=FULL`) com as tabelas `sessions`, `tasks` e `daily_anchors`
- `tasks.md` — espelho em Markdown de **todas** as tarefas (pendentes e concluídas) em todos os modos
- `inbox.md` — espelho em Markdown da Inbox atualizado automaticamente
- `context_stack.md` — âncora do dia, sessão ativa e pilha de checkpoints recentes

---

## Instalação no computador (Linux)

### Opção 1: Repositório APT (recomendado — Ubuntu / Debian / Mint / Pop!_OS)

Adicione o repositório uma única vez para instalar e receber atualizações automáticas:

```bash
curl -fsSL https://marceloroberto.github.io/mindshift/mindshift.gpg | sudo tee /usr/share/keyrings/mindshift.gpg > /dev/null
echo "deb [arch=all signed-by=/usr/share/keyrings/mindshift.gpg] https://marceloroberto.github.io/mindshift stable main" | sudo tee /etc/apt/sources.list.d/mindshift.list
sudo apt update && sudo apt install mindshift
```

Depois, sempre que sair uma versão nova:

```bash
sudo apt update && sudo apt upgrade
```

### Opção 2: Pacote `.deb` avulso

Baixe o arquivo `mindshift_<versao>_all.deb` na página de [Releases](https://github.com/marceloroberto/mindshift/releases) (ou gere localmente com `./packaging/build-deb.sh 0.1.0`) e instale com:

```bash
sudo apt install ./mindshift_0.1.0_all.deb
```

Isso instala automaticamente o comando `mindshift`, o atalho no menu de aplicativos, o ícone e as dependências (`python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-ayatanaappindicator3-0.1`, `libnotify-bin`).

Para gerar um novo release `.deb` e atualizar o repositório APT automaticamente no GitHub Actions, basta criar e enviar uma tag `v*` (ex.: `git tag v0.2.0 && git push origin v0.2.0`).

### Opção 3: Instalação manual (qualquer distro Linux)

#### Pré-requisitos
- **Python 3.11+** (o core e o CLI usam apenas biblioteca padrão — zero dependências)
- **`notify-send`** (`libnotify-bin` no Debian/Ubuntu, `libnotify` no Fedora/Arch) para notificações nativas
- **Para a interface gráfica nativa (padrão, sem `pip`):**
  - **Ubuntu / Debian:** `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 libnotify-bin`
  - **Fedora:** `sudo dnf install python3-gobject gtk3 libayatana-appindicator-gtk3 libnotify`
  - **Arch Linux:** `sudo pacman -S python-gobject gtk3 libayatana-appindicator libnotify`
- **Opcional (interface PySide6):** `pip install PySide6` ou `pip install '.[gui]'`

### Passo a passo

1. Clone o repositório:
   ```bash
   git clone https://github.com/marceloroberto/mindshift.git
   cd mindshift
   ```

2. Torne o launcher executável e crie o comando `mindshift` no seu `PATH`:
   ```bash
   chmod +x mindshift.py
   mkdir -p ~/.local/bin
   ln -sf "$(pwd)/mindshift.py" ~/.local/bin/mindshift
   ```
   > Certifique-se de que `~/.local/bin` está no seu `PATH` (na maioria das distros já está).

3. Teste se está funcionando:
   ```bash
   mindshift status
   mindshift gui
   ```

### Instalação opcional como pacote Python
```bash
pip install .
# ou com PySide6:
pip install '.[gui]'
```

---

## Uso pelo CLI

```bash
mindshift start criacao
mindshift task add "Escrever plano de aula" --mode criacao --anchor
mindshift task add "Responder e-mails" --mode varredura
mindshift task list                 # filtra pelo modo ativo
mindshift task list --all           # mostra todos os modos
mindshift task done 1
mindshift capture "Testar prompt X" # salva na Inbox sem sair do modo
mindshift start reuniao --note "Parei no controller de auth"
mindshift stop --note "Falta revisar slides"
mindshift start buffer
mindshift anchor "Fechar aula de quinta"
mindshift status
mindshift status --json             # saída pronta para Waybar/Polybar
mindshift summary
mindshift report --period day
mindshift report --period week
mindshift report --period month --date 2026-12-28
mindshift report --period custom --start 2026-12-27 --end 2026-12-28 --mode criacao --mode reuniao
mindshift report --period month --csv relatorio.csv
mindshift gui
```

---

## Integração com Waybar

```jsonc
"custom/mindshift": {
  "exec": "mindshift status --json",
  "interval": 5,
  "return-type": "json",
  "on-click": "mindshift gui"
}
```

---

## Estrutura do projeto

```text
mindshift/
├── mindshift.py               # Launcher executável (CLI e GUI)
├── pyproject.toml             # Metadados do pacote Python
├── README.md
├── mindshift/
│   ├── models.py              # Constantes, dataclasses e textos do guia
│   ├── db.py                  # Schema e conexão SQLite (state.db)
│   ├── markdown_sync.py       # Sincronização de tasks.md, inbox.md e context_stack.md
│   ├── notifier.py            # Notificações nativas via notify-send
│   ├── core.py                # Lógica de negócio desacoplada (MindshiftService)
│   ├── cli.py                 # Interface CLI (Fase 1)
│   ├── gui_gtk.py             # Interface desktop nativa GTK 3 (zero deps pip)
│   └── gui.py                 # Interface desktop PySide6 (opcional)
└── tests/
    └── test_core.py           # Testes automatizados (unittest)
```

---

## Testes

```bash
python3 -m unittest discover -s tests -v
```
