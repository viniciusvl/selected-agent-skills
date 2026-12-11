# selected-agent-skills

Uma coleção de **skills para agentes de código** (Claude Code, OpenCode e afins) que eu uso nos
meus projetos.

**Cada pasta é uma skill.** Uma skill é uma pasta com um `SKILL.md` (instruções que o agente
carrega quando a tarefa combina com a descrição da skill) e, às vezes, arquivos de apoio:
`references/` com material de consulta e `scripts/` com utilitários que o agente executa.

## Destaque: `workflow-claude` com painel dos agentes

![Painel dos agentes: lista de tasks à esquerda; à direita a task selecionada com subtarefas, resumo da sessão e a atividade do agente ao vivo](workflows/claude/assets/painel.png)

A skill [`workflow-claude`](workflows/claude/) organiza o desenvolvimento em loop guiado por spec:

- o **Claude Code é o orquestrador**: planeja, escreve as specs e as issues no GitHub, dispara os
  agentes, revisa cada PR (com um subagente revisor) e decide o que está pronto;
- **agentes DeepSeek (OpenCode) executam** as tasks em passos pequenos, com testes e um commit por passo.

Antes de começar, ela roda `scripts/check_env.py`, que confere se o **opencode** está instalado
e se o modelo, o `gh` e o git estão prontos. Assim o agente não gasta tokens escrevendo essas
verificações. Ela também traz um **painel HTML pronto** (`workflows/claude/scripts/`), que o agente só copia e roda,
sem gastar tokens escrevendo interface. Colocar o painel no ar e enviar a URL ao usuário é
**obrigatório** antes do primeiro executor.

A skill **contém a `pr-reviewer`** (`workflows/claude/pr-reviewer/`): todo PR de executor é
revisado por um subagente Claude com essa skill antes do merge. Instale junto no projeto:

```bash
cp -r workflows/claude/pr-reviewer <seu-projeto>/.claude/skills/pr-reviewer
```

Painel:

```bash
cp workflows/claude/scripts/agent_dashboard.* <seu-projeto>/tools/
cd <seu-projeto> && python tools/agent_dashboard.py   # abre http://127.0.0.1:8765
```

O painel atualiza sozinho e mostra:

- o que está **executando agora**;
- cada task com a etapa atual, as minitasks, o próximo passo e as revisões;
- a **atividade ao vivo** do agente: arquivos, comandos e testes;
- o **custo em US$** por task e o total;
- o log do runner;
- as **issues do GitHub**, que dá para ler inteiras, com os comentários, sem sair da página.

Usa só a biblioteca padrão do Python e o `gh`, e escuta apenas em `127.0.0.1`.

## Skills

| Pasta | Skill | O que faz |
|---|---|---|
| [`cpp-pro/`](cpp-pro/) | `cpp-pro` | Escreve, otimiza e depura C++ moderno (C++20/23): concepts, ranges, coroutines, templates, SIMD, gerenciamento de memória, concorrência e builds com CMake. |
| [`database-schema-designer/`](database-schema-designer/) | `database-schema-designer` | Projeta schemas de banco (PostgreSQL por padrão; MySQL, SQLite, MongoDB): tabelas, chaves, relacionamentos, constraints, índices guiados pelas queries reais, ERDs e migrations reversíveis. Fonte: [OneWave-AI/claude-skills](https://github.com/OneWave-AI/claude-skills/tree/main/database-schema-designer) (MIT). |
| [`fastapi/`](fastapi/) | `fastapi` | Boas práticas e convenções de FastAPI: rotas, modelos Pydantic, dependências, respostas, streaming/SSE e como servir frontends. |
| [`frontend/`](frontend/) | `impeccable` | Design de frontend: criar, redesenhar, criticar, auditar, polir e animar interfaces (sites, landing pages, dashboards, componentes, telas iOS/Android, design system). |
| [`pr-reviewer/`](pr-reviewer/) | `pr-reviewer` | Revisão de Pull Requests do GitHub: baixa metadados, diff, comentários e commits com o `gh`, monta uma pasta de revisão, analisa o código com critérios definidos e pode adicionar comentários inline. |
| [`workflows/claude/`](workflows/claude/) | `workflow-claude` | Desenvolvimento em loop guiado por spec: o **Claude Code orquestra** (planeja, escreve specs e issues, opera o script de loops, revisa e aprova) e **agentes DeepSeek executam** as tasks em passos pequenos, com testes e um commit por passo. Contém a skill `pr-reviewer` (revisão obrigatória de todo PR por subagente) e um painel HTML pronto (`scripts/agent_dashboard.*`), obrigatório, para acompanhar os agentes e as issues ao vivo. |
| [`workflows/deepseek/`](workflows/deepseek/) | `workflow-deepseek` | O mesmo loop guiado por spec, mas só com DeepSeek: um orquestrador DeepSeek (thinking alto) planeja e revisa, e executores DeepSeek (thinking baixo) implementam. |

## Como usar

Copie a pasta da skill para o diretório de skills do seu agente:

```bash
# Claude Code: skill só deste projeto
cp -r fastapi <seu-projeto>/.claude/skills/

# Claude Code: skill para todos os projetos
cp -r fastapi ~/.claude/skills/

# OpenCode
cp -r fastapi <seu-projeto>/.opencode/skills/
```

O agente carrega a skill sozinho quando a tarefa combina com a `description` do `SKILL.md`.
Você também pode chamá-la pelo nome (por exemplo, `/pr-reviewer`).

## Créditos e licenças

Algumas skills são de terceiros e mantêm a licença e a autoria originais:

- `cpp-pro`: [Jeffallan](https://github.com/Jeffallan), licença MIT.
- `fastapi`: skill oficial do [FastAPI](https://fastapi.tiangolo.com/).
- `impeccable` (`frontend/`): licença Apache 2.0.
- `pr-reviewer`: [SpillwaveSolutions/pr-reviewer-skill](https://github.com/SpillwaveSolutions/pr-reviewer-skill), licença MIT.

As skills `workflow-claude` e `workflow-deepseek` são minhas.
