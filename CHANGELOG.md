# Changelog

Todas as mudanças notáveis do projeto **Mindshift** são documentadas neste arquivo.

## [Não lançado] - 2026-12-31

### Adicionado
- **Relatório de tempo trabalhado por área** na interface desktop (GTK 3 e PySide6) via botão **Relatório** no topo da janela:
  - Filtros de período: **Dia**, **Semana**, **Mês**, **Ano** e **Personalizado** (`De:` / `Até:`).
  - Navegação rápida entre períodos (**◀**, **Hoje**, **▶**).
  - Filtro livre por áreas (**Criação**, **Varredura**, **Reunião**, **Buffer**) com atalhos **Todas** e **Limpar**.
  - Cards de resumo (**Tempo Total**, **Sessões**, **Área Principal**, **Tarefas Concluídas**), barras proporcionais coloridas por área, histórico detalhado de sessões e botão **Exportar CSV**.
- **Comando CLI `mindshift report`** com suporte a `--period`, `--date`, `--start`, `--end`, `--mode` (repetível), `--json` e `--csv`.
- **Espelho `tasks.md`** em `~/.local/share/mindshift/tasks.md` mantendo todas as tarefas (pendentes e concluídas) de todos os modos salvas em Markdown além do SQLite.
- **Filtro `Concluídas`** na lista de tarefas da interface gráfica (ao lado de **Todos os modos**) para visualizar e reabrir tarefas concluídas.
- **Novos testes automatizados** cobrindo persistência após reinicialização, âncora persistente, troca automática entre fluxos, cálculos de período/filtro de relatório e exportação CSV.

### Alterado
- **Troca automática entre flows:** removida a janela modal que pedia onde/quando você parou ao entrar em **Reunião** (ou trocar de modo). O sistema agora encerra e registra automaticamente o horário e a duração do relógio anterior, exibindo a última transição automática no card de checkpoint quando não houver nota manual.
- **Durabilidade do SQLite (`state.db`):** ativados `PRAGMA journal_mode = WAL` e `PRAGMA synchronous = FULL` com timeout de conexão para garantir persistência imediata das tarefas e sessões após reiniciar o computador.
- **Âncora do dia persistente:** tarefas marcadas como âncora (`is_anchor = 1`) e ainda pendentes continuam visíveis mesmo após mudança de dia ou reinicialização até serem concluídas.
- **CLI `mindshift start`:** removida a dica solicitando `--note` ao iniciar reunião.

---

## [0.1.0] - 2026-12-27

### Adicionado
- Versão inicial MVP do Mindshift com lógica desacoplada (`MindshiftService`), CLI completo e saída JSON compatível com Waybar/Polybar.
- 4 modos mentais (**Criação**, **Varredura**, **Reunião**, **Buffer**), captura rápida para **Inbox**, **Âncora do dia (★)** e **Checkpoints**.
- Interface desktop horizontal minimalista em **GTK 3** (padrão) e **PySide6** (opcional), com bandeja do sistema e notificações nativas (`notify-send`).
- Persistência local híbrida em SQLite (`state.db`) e Markdown (`inbox.md`, `context_stack.md`).
- Empacotamento `.deb`, repositório APT via GitHub Pages e workflows de release no GitHub Actions.
