# selected-agent-skills

Uma coleção de **skills para agentes de código** (Claude Code, OpenCode e afins) que eu uso nos
meus projetos.

**Cada pasta é uma skill.** Uma skill é uma pasta com um `SKILL.md` (instruções que o agente
carrega quando a tarefa combina com a descrição da skill) e, às vezes, arquivos de apoio:
`references/` com material de consulta e `scripts/` com utilitários que o agente executa.

## Skills

| Pasta | Skill | O que faz |
|---|---|---|
| [`cpp-pro/`](cpp-pro/) | `cpp-pro` | Escreve, otimiza e depura C++ moderno (C++20/23): concepts, ranges, coroutines, templates, SIMD, gerenciamento de memória, concorrência e builds com CMake. |
| [`fastapi/`](fastapi/) | `fastapi` | Boas práticas e convenções de FastAPI: rotas, modelos Pydantic, dependências, respostas, streaming/SSE e como servir frontends. |
| [`frontend/`](frontend/) | `impeccable` | Design de frontend: criar, redesenhar, criticar, auditar, polir e animar interfaces (sites, landing pages, dashboards, componentes, telas iOS/Android, design system). |
| [`pr-reviewer/`](pr-reviewer/) | `pr-reviewer` | Revisão de Pull Requests do GitHub: baixa metadados, diff, comentários e commits com o `gh`, monta uma pasta de revisão, analisa o código com critérios definidos e pode adicionar comentários inline. |
| [`workflows/claude/`](workflows/claude/) | `workflow-claude` | Desenvolvimento em loop guiado por spec: o **Claude Code orquestra** (planeja, escreve specs e issues, opera o script de loops, revisa e aprova) e **agentes DeepSeek executam** as tasks em passos pequenos, com testes e um commit por passo. Inclui um painel HTML pronto (`scripts/agent_dashboard.*`) para acompanhar os agentes e as issues ao vivo. |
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
