---
name: workflow-claude
description: >-
  Workflow de desenvolvimento em loop spec-driven com o Claude Code como orquestrador e agentes
  DeepSeek como executores. O Claude Code é o cérebro e o dono do processo: planeja, abre issues
  no GitHub com spec e critérios de aceite, ESCREVE E OPERA o script gerenciador de loops no
  computador (resiliente a queda de internet/processo, com monitor de logs, erros e loops
  travados), despacha as tarefas para terminais OpenCode com DeepSeek V4.1 Flash (thinking
  baixo), revisa cada entrega e só encerra o loop quando todos os critérios de aceite passam e
  ele aprova. Use esta skill sempre que o usuário pedir para implementar algo de forma autônoma
  ou em loop, mencionar "spec driven", "orquestrador", "agente executor", "agentes
  implementando", "loop até concluir", "commit a cada passo", "testes a cada passo", "task em
  loop", "Claude orquestrando DeepSeek", ou quando houver um backlog/roadmap que precisa ser
  executado com qualidade, rastreabilidade e commits pequenos. Inclui o papel do orquestrador de
  explicar planos de tarefas grandes e complexas com objetivo, motivação e impacto antes de
  iniciar a implementação. A skill CONTÉM e EXIGE duas peças: a skill `pr-reviewer` (embutida
  em `pr-reviewer/`, usada por um subagente para revisar todo PR) e o painel HTML de
  acompanhamento dos agentes (`scripts/agent_dashboard.*`), que o orquestrador deve colocar no
  ar e entregar ao usuário antes de despachar o primeiro executor.
---

# Workflow Claude Code → DeepSeek

Um workflow para levar uma tarefa do "pedido" até o "pronto" usando **dois modelos com papéis
diferentes**:

- **Claude Code** = orquestrador. Planeja, escreve a spec, cria e opera o script gerenciador de
  loops, dispara os executores, revisa e é a autoridade de "pronto".
- **DeepSeek (OpenCode)** = executor. Implementa a issue em pequenos passos, roda os gates e
  entrega um PR.

A ideia central continua a mesma: **a spec é o contrato**. Cada volta do loop entrega o **menor
incremento verificável**, roda os testes na hora e faz commit. Nada é considerado pronto por
opinião — só por evidência (teste, comando, aceite do revisor).

> **O Claude Code é o modelo que cria o script e orquestra os agentes.** Ele não é um executor
> a mais: ele escreve o `loop-manager`, gera os prompts, dispara as sessões DeepSeek, lê logs,
> resolve conflitos, revisa diffs e decide o próximo passo. Os executores DeepSeek só
> implementam dentro da issue que receberam.

## Checklist obrigatório antes do primeiro despacho

Não despache nenhum executor sem cumprir **todos** os itens. Eles não são opcionais nem
"boas práticas": são parte do workflow e o usuário cobra por eles.

1. **Ambiente:** `python <skill>/scripts/check_env.py` → `PRONTO` (ver Passo 0).
2. **Skill de revisão instalada no projeto:** a `pr-reviewer` vem **dentro desta skill**
   (`<skill>/pr-reviewer/`). Copie para o projeto:
   `mkdir -p .claude/skills && cp -r <skill>/pr-reviewer .claude/skills/pr-reviewer`.
   Toda revisão de PR é feita por um subagente com essa skill (ver "Revisão").
3. **Painel HTML no ar e entregue ao usuário:** copie `scripts/agent_dashboard.*` para
   `tools/`, **inicie o servidor em segundo plano** e **envie ao usuário a URL**
   (`http://127.0.0.1:8765`, ou outra porta por projeto) na mesma mensagem em que disser que os
   agentes começaram. Só copiar os arquivos não basta: o painel precisa estar rodando e o
   usuário precisa saber onde abrir (ver "Painel HTML de acompanhamento").
4. **Marcadores de conclusão:** ao mergear cada task, crie `specs/done/Txx` (no mesmo PR de
   fechamento ou num PR `chore`), senão o painel mostra tasks prontas como "parada".

## Quando usar

- Implementar uma feature, correção ou migração que precisa de várias etapas.
- Executar um backlog/roadmap com qualidade e histórico rastreável.
- Quando o usuário quer autonomia ("faça até terminar"), mas com pontos de controle.
- Quando se quer **economizar no modelo caro**: o Claude decide e revisa; o DeepSeek implementa
  em volume.

Não use para uma alteração trivial de um arquivo que você já sabe fazer e verificar de imediato;
aí o custo do ritual (script, issues, PRs) é maior que o ganho.

## Passo 0: verificar o ambiente (sempre, antes de tudo)

Antes de planejar ou despachar qualquer task, rode o verificador pronto. **Não escreva
verificações próprias**: o script já cobre tudo e imprime uma linha por item.

```bash
python <skill>/scripts/check_env.py                     # modelo padrão: deepseek/deepseek-flash
python <skill>/scripts/check_env.py --model <provedor/modelo>
```

Ele confere:
- o **opencode** instalado e a versão;
- o **modelo do executor** aparecendo em `opencode models`;
- o **gh** instalado e autenticado;
- o **git**, se a pasta atual é um repositório, e o **Python 3.10+**.

O verificador só lê o ambiente: não instala nada e não mostra chaves nem tokens.

- Saída `PRONTO` (código 0): siga o workflow.
- Saída `FALTANDO N item(ns)` (código 1): **pare**. Mostre ao usuário as linhas `[X]` e a dica
  `->` de cada uma (por exemplo, `npm i -g opencode-ai` ou `opencode auth login`) e peça que ele
  instale ou configure. Não instale nada por conta própria e não comece o loop sem o executor.
- Linhas `[!]` são avisos (por exemplo, `opencode models` demorou ou falhou): repita o comando ou
  confira à mão antes de seguir.

## Por que dois modelos

| | Claude Code (orquestrador) | DeepSeek (executor) |
|---|---|---|
| Papel | planejar, revisar, decidir, operar o loop | implementar passo a passo |
| Força | raciocínio de arquitetura, leitura ampla de contexto, crítica de código | custo baixo por token, velocidade, execução repetitiva |
| Custo | alto por token, poucas chamadas | baixo por token, muitas chamadas |
| Escrita de código | só em conflito/ajuste pontual, sempre re-revisado | é o trabalho principal |

O gargalo de qualidade fica no revisor, não no executor. Por isso o executor pode rodar com
thinking baixo: ele não precisa adivinhar se está pronto — a spec diz, e o Claude confere.

## Arquitetura dos dois papéis

### 1. Claude Code — orquestrador

- É a sessão que recebe esta skill. Roda no terminal/IDE com Bash, edição de arquivos e `gh`.
- Planeja as tarefas e as divide em **issues do GitHub**, cada uma com spec, critérios de
  aceite, plano de testes e não-escopo.
- **Escreve o script `loop-manager`** (seção própria abaixo) e é responsável por operá-lo:
  iniciar, parar, inspecionar, corrigir, versionar. O script é código do projeto, revisado como
  qualquer outro código.
- Mantém a fila, despacha para os executores, revisa cada entrega e aprova ou devolve para
  correção.
- **Roda os gates por conta própria** antes de aprovar. Não aceita o "passou" do executor sem
  evidência: reexecuta o gate barato no diff e o gate completo no merge.
- É a autoridade de "pronto": só ele fecha a issue e decide que o loop terminou.
- **Revisa e resolve os conflitos do PR** com a base (`develop`): entende os dois lados, preserva
  o comportamento correto conforme a spec, resolve o merge, roda os gates de novo e atualiza o
  PR. Conflito não se resolve "no chute" nem descartando mudanças sem análise.
- **Não implementa a feature no lugar do executor.** Se o código está errado, devolve com
  feedback específico (arquivo, linha, critério, evidência). A exceção é o merge de conflito e
  ajustes triviais de infraestrutura do loop, que precisam de revisão própria.

### 2. Agentes executores DeepSeek

- São **sessões headless do OpenCode** (`opencode run`) apontando para **DeepSeek V4.1 Flash**
  com **thinking baixo** — o executor não precisa de raciocínio caro, porque o Claude revisa.
- Recebem uma issue/task e executam o loop spec-driven: menor passo → implementar → rodar
  testes/gates → commit → registrar progresso → abrir PR.
- Entregam o resultado ao orquestrador para avaliação.
- Se o Claude rejeitar, recebem o feedback específico, corrigem **na mesma branch/PR** e entregam
  de novo, até a aprovação.
- **A cada tarefa terminada, o orquestrador abre uma nova sessão** para o executor, com o estado
  atualizado (spec, `progress.md`, issue, branch/PR, últimos testes). O novo agente continua
  sabendo exatamente o andamento — nunca recomeça do zero.
- O executor não revisa nem aprova o próprio trabalho; a autoridade de "pronto" é do Claude Code.

### Fluxo

```
Claude Code:  planeja → escreve spec + issue no GitHub → grava o estado → despacha
executor:     cria branch nova a partir de develop
              → loop spec-driven (implementa/testa/commita por passo)
              → abre PR da branch para develop → entrega
Claude Code:  lê o diff e os logs, roda os gates, revisa os critérios de aceite
              ├─ aprovado  → merge do PR em develop (CI verde), fecha a issue
              └─ rejeitado → feedback específico → executor corrige na mesma branch/PR
                              → entrega de novo → Claude revisa...
release:      Claude Code/integrador abre o PR develop → main (Git Flow) nos milestones
```

O loop só termina quando **todos os critérios de aceite** passam, com evidência, e o **Claude
Code aprova**. O orquestrador é quem garante que o executor não "declare pronto" sem evidência.

## Claude Code: como planejar tarefas grandes

Quando a tarefa é **grande ou complexa** (várias áreas, arquitetura, migração, muitos arquivos ou
agentes, prazo e risco altos), o orquestrador não deve começar a implementar nem mandar
implementar de imediato. Antes de iniciar o loop, ele **explica o plano de forma detalhada**, para
que o usuário e os demais agentes entendam não só o "o quê", mas o "porquê" e as consequências.

O plano deve cobrir, no mínimo:

- **Objetivo:** o resultado observável que se quer alcançar e os critérios de aceite. Deixe
  claro o que estará diferente no fim e como saberemos que deu certo.
- **Motivação:** por que fazer isso agora, qual problema real resolve, o que acontece se não for
  feito, quais alternativas foram consideradas e por que este caminho foi escolhido. O "porquê"
  evita que o plano pareça uma lista arbitrária de tarefas.
- **Impacto:** o que muda no produto e no código (áreas/arquivos, dados, APIs, UX, performance,
  compatibilidade, dependências), o que pode quebrar, o custo/esforço aproximado, os riscos e
  como reverter. Impacto inclui também o que **não** será afetado (não-escopo).
- **Decomposição:** fases/milestones, tasks, ordem, dependências e pontos de parada. Mostre como
  cada fase aproxima do objetivo e o que pode ser entregue/validado antes da próxima.
- **Verificação:** quais gates, testes, evidências e revisões provam cada critério, e em que
  momento serão rodados — e quem roda (executor no passo, Claude no merge).
- **Premissas e dúvidas:** o que foi assumido, o que precisa ser confirmado e quais decisões
  dependem do usuário. Pergunte em vez de adivinhar; ambiguidade não resolvida vira retrabalho.

O plano deve ser compreensível para quem não participou do contexto: explique o "porquê" antes do
"como", use exemplos concretos e, quando ajudar, um diagrama/fluxo simples. O usuário precisa
poder **aprovar, ajustar ou rejeitar o plano antes de o loop começar**.

O nível de detalhe cresce com o tamanho, o risco e o número de agentes. Para uma tarefa grande, um
plano raso é um risco tão grande quanto não planejar.

## Artefatos (o contrato)

```
specs/<slug>/
├── spec.md       # objetivo, escopo, critérios de aceite e plano de testes
├── progress.md   # log append-only de passos, commits, testes e decisões
├── handoff.md    # estado atual: branch, PR, último feedback, próximo passo
└── review.md     # parecer do revisor (opcional; pode ficar no progress.md)
```

O `spec.md` é a fonte da verdade. O `progress.md` é a caixa-preta do loop: qualquer agente que
entrar no meio entende o que já foi feito, o que passou, o que falhou e por quê. O `handoff.md`
(ou um campo equivalente no estado do script) é o que o orquestrador entrega ao **próximo**
executor.

## O ciclo

```
enquanto não estiver pronto:
  1. PLANEJAR   → escolher o menor próximo passo que aproxima do critério de aceite
  2. IMPLEMENTAR→ fazer a mudança (código, teste, doc)
  3. VERIFICAR  → rodar os gates/testes do projeto
  4. SE VERMELHO→ corrigir antes de qualquer commit; não avançar
  5. COMMITAR   → um commit pequeno e lógico, referenciando a spec
  6. REGISTRAR  → anexar ao progress.md (passo, commit, resultado dos testes)
  7. ENTREGAR   → abrir/atualizar o PR e devolver o resultado ao orquestrador
  8. REVISAR    → Claude Code compara diff e evidência com cada critério de aceite
  9. DECIDIR    → se algum critério falhou, devolve feedback específico e volta ao passo 1
pronto = todos os critérios de aceite passam E o Claude Code aprova
```

Regras do ciclo:

- **Um passo = um commit.** O commit é a unidade de revisão e de rollback.
- **Teste faz parte do passo**, não é uma etapa posterior. Se não há teste para o comportamento,
  crie o teste (ou defina a evidência manual) antes de dizer que o passo terminou.
- **Passo pequeno e reversível.** Se o passo não cabe em uma frase ("adiciona X", "corrige Y"),
  ele ainda não está decomposto o suficiente.
- **Nunca commitar árvore vermelha.** Se o gate falhar, corrija e rode de novo; o commit só sai
  com evidência verde.
- **O loop é finito.** Tenha limite de iterações/tempo e condição de escalonamento (ver "Parada e
  escalonamento").

## Sessões, estado e continuidade

Claude Code **não reutiliza a sessão do executor** de uma tarefa para outra. A cada tarefa
terminada (ou nova tentativa), ele abre uma **nova sessão** do OpenCode — mas com o estado da
tarefa atualizado. Nada de "recomeçar do zero" nem de depender da memória do chat anterior.

Antes de fechar uma sessão, o estado precisa estar em disco e no GitHub:

- a issue do GitHub (número/URL) e a spec (`specs/<slug>/spec.md`);
- o `progress.md` com o último passo, commit, testes e decisões;
- o `handoff.md` com branch/PR/worktree em uso e o que já foi mergeado;
- o resultado da última revisão: aprovado, ou o feedback exato do que falta;
- o próximo passo concreto e qualquer bloqueio.

O novo executor começa lendo esses artefatos e o `git status`, confirma o estado e continua do
ponto exato. **O orquestrador é a fonte da verdade**, mas o estado vive fora do agente (issue,
repositório, `progress.md`, SQLite do script) para sobreviver a quedas de processo e de rede.

## Script gerenciador de loops (loop-manager)

**É dever do Claude Code criar e operar** um script que roda no computador (fora do agente) e
gerencia os loops. É a infraestrutura do workflow: mantém a fila, inicia as sessões dos
executores, entrega os resultados para revisão, reinicia o que cair e vigia erros e travamentos.

O script não substitui o julgamento do orquestrador. Ele automatiza **mecânica** (fila, retry,
timeout, logs); o mérito técnico (aprovar ou não) continua sendo do Claude Code — chamado de
forma headless (`claude -p`) ou por uma sessão supervisionada do próprio Claude Code.

### Estrutura recomendada

```
scripts/loop/
├── loop.py            # entrypoint (ou loop.mjs); sem dependências exóticas
├── loop.config.json   # repositório, labels, modelos, gates, timeouts, limites
├── state.db           # SQLite: issues, tentativas, leases, transições (fora do git)
├── prompts/           # prompts gerados pelo Claude Code (dispatch + review)
└── logs/<issue>/      # logs estruturados por tentativa (fora do git)
```

### Fila e despacho

- Ler as **issues do GitHub** (por label/assignee) via `gh`, mantendo fila persistente: uma issue
  = uma task.
- Evitar despachar a mesma issue duas vezes (idempotência por `issue + tentativa`).
- Serializar tarefas que mexem nos mesmos arquivos/branch; permitir concorrência só quando as
  áreas não se sobrepõem (worktrees separadas).
- Iniciar o executor DeepSeek com o prompt contendo issue, spec, `progress.md`/`handoff.md` e o
  próximo passo:

  ```bash
  opencode run --model deepseek/deepseek-flash --auto --format json \
    --title "issue-$N-t$T" "$(cat prompts/issue-$N.md)" \
    | tee "logs/$N/run-$T.jsonl"
  ```

  (O thinking baixo é configurado na variante do modelo/agente no `opencode.json`; confirme o
  identificador com `opencode models` antes de fixar no config.)

- Ao terminar, **entrega o resultado ao Claude Code** para revisão. Aprovado → fecha a issue e
  segue; rejeitado → grava o feedback, reenfileira e abre uma nova sessão para corrigir.

### Revisão pelo Claude Code (dois modos)

1. **Supervisionado (padrão).** O script pausa no checkpoint `review` e avisa (notificação, log,
   `gh issue comment`). O usuário invoca o Claude Code, que revisa com contexto completo e
   responde no PR/issue. É o modo mais previsível e o recomendado no começo.
2. **Automático.** O script chama o Claude Code headless só para o parecer, com escopo de
   ferramentas e orçamento limitados:

   ```bash
   claude -p --model sonnet --output-format json \
     --allowedTools "Bash(gh *)" "Bash(git *)" "Bash(bash scripts/loop/*)" Read Grep \
     --permission-mode acceptEdits --max-turns 40 --max-budget-usd 3 \
     --json-schema "$(cat scripts/loop/verdict.schema.json)" \
     "$(cat prompts/review-$N.md)" > "logs/$N/review-$T.json"
   ```

   Nunca use `--dangerously-skip-permissions` no modo automático, e nunca dê ao revisor permissão
   para dar push em `main` ou force-push. O parecer volta estruturado (`approved`,
   `changes_requested`, `blocked`) com critério → evidência.

### Máquina de estados

```
queued → dispatching → running → delivered → reviewing → approved → merging → done
                          │           │            │
                          │           │            └→ changes_requested → queued (com feedback)
                          │           └→ blocked (escala para o usuário)
                          └→ crashed/stuck → retry com backoff → blocked após o limite
```

Cada transição é registrada **antes** da ação (write-ahead) e é idempotente: se o processo morrer
no meio, a reconciliação no boot sabe o que estava em voo.

### Resiliência e recuperação

- Persistir o estado (SQLite/JSON) com **escrita atômica** e lock; cada transição idempotente.
- Detectar processo morto, sessão travada, timeout e perda de rede; **reiniciar** com backoff
  exponencial e limite de tentativas (ex.: 30 s, 2 min, 10 min; depois escalar).
- Retomar do último checkpoint (issue, passo, commit, branch/PR) em vez de refazer tudo.
- Se o próprio orquestrador cair, o script (ou um supervisor/watchdog) reinicia a sessão e
  recarrega o estado do disco.
- Usar **leases/heartbeats** para saber se um executor está vivo; leases vencidos podem ser
  recuperados com segurança.
- Nunca deixar uma task "meio-feita": registre a transição antes de agir e reconcilie ao
  reiniciar.

### Monitor de logs e erros

- Acompanhar (tail) os logs dos executores e os do próprio loop.
- Classificar o erro: falha de teste/build (o executor corrige), erro de infraestrutura/rede (o
  script reinicia), crash do agente (o script reabre a sessão) ou bloqueio de negócio (escala).
- Ao encontrar erro, **chamar o Claude Code** com o trecho relevante do log e o contexto da task
  para diagnosticar; deduplicar erros repetidos e aplicar cooldown para não entrar em loop de
  mensagens.
- Registrar cada erro, decisão e ação no log estruturado e no `progress.md`.

### Monitor de tempo e loops travados

- Definir deadline por task e por passo; acompanhar **heartbeat/progresso** (novo commit,
  `progress.md`, atividade no log).
- Se não houver progresso por X minutos, marcar como **travado**; tentar nudge/restart; se
  continuar, escalar com um resumo do que estava fazendo.
- Medir iterações, tempo total, retries, tarefas concluídas e custo estimado (tokens do executor,
  orçamento de revisão); expor em um comando de `status`.
- O loop nunca pode ficar rodando indefinidamente sem supervisão: sempre há timeout, detecção de
  travamento e escalonamento.

### Observabilidade, segurança e configuração

- Logs estruturados, códigos de saída claros e um comando de **status** (fila, task atual, última
  revisão, erros, tempos, custo).
- Não logar segredos/tokens; usar variáveis de ambiente; menor privilégio; nunca force-push.
- Configurável por arquivo/ambiente: repositório, labels, modelos, variante de thinking do
  executor, comandos de gate, timeouts, concorrência, limites de retry e orçamento de revisão.
- Ter modo **dry-run** e testes do próprio script (máquina de estados, retomada, detecção de
  travamento) antes de confiar nele em produção.
- Versionar o script no repositório (ou em um repositório de infra) e documentar como iniciar,
  parar, inspecionar e recuperar.

### Configuração de referência

```json
{
  "repo": "owner/repo",
  "base_branch": "develop",
  "release_branch": "main",
  "labels": {
    "ready": "loop:ready",
    "running": "loop:running",
    "review": "loop:review",
    "blocked": "loop:blocked",
    "done": "loop:done"
  },
  "orchestrator": {
    "kind": "claude-code",
    "mode": "supervised",
    "review_model": "sonnet",
    "max_usd_per_review": 3
  },
  "executor": {
    "kind": "opencode",
    "cmd": "opencode run",
    "model": "deepseek/deepseek-flash",
    "thinking": "low",
    "max_parallel": 2
  },
  "gates": {
    "quick": "bash scripts/loop/verify.sh --quick",
    "full": "bash scripts/loop/verify.sh --full"
  },
  "timeouts": { "task_min": 45, "stuck_min": 10, "heartbeat_s": 30 },
  "retries": { "max": 3, "backoff_s": [30, 120, 600] }
}
```

### Esqueleto do loop

```
while True:
    issue = queue.next_ready()                  # idempotente, persistida
    state = load_state(issue)                   # checkpoint: spec, progress, handoff, PR
    session = start_executor(issue, state)      # opencode run + DeepSeek Flash, thinking baixo
    result = wait_with_heartbeat(session,       # monitora tempo/log
                                 timeout=task_timeout)
    if crashed_or_stuck(result):
        restart_or_escalate(session, issue, logs=tail(session))
        continue
    verdict = ask_orchestrator_review(issue, result)   # Claude Code (interativo ou claude -p)
    if verdict.decision == "approved":
        run_gates(full=True)                    # o orquestrador reexecuta antes do merge
        merge_pr(issue)                         # CI verde; branch removida
        close_issue(issue)
        mark_done(issue)
    elif verdict.decision == "blocked":
        escalate(issue, verdict)
    else:
        save_feedback(issue, verdict.feedback)
        requeue(issue)                          # nova sessão com estado + feedback
```

## Spec: o padrão de qualidade

Uma spec ruim produz um loop infinito. Uma spec boa produz um loop curto.

Cada critério de aceite precisa ser **observável e testável**:

- comando + saída esperada, ou
- um teste que falha antes e passa depois, ou
- para UI/subjetivo: um roteiro manual explícito + evidência (print/vídeo) e quem valida.

Inclua:

- **Objetivo** em uma frase.
- **Contexto** e restrições (plataforma, compatibilidade, orçamento, o que não pode quebrar).
- **Escopo** e **não-escopo** (o não-escopo evita o loop crescer sem controle).
- **Critérios de aceite** numerados, verificáveis.
- **Plano de testes** com os comandos reais que o implementador deve rodar.
- **Riscos/dependências** e o que fazer se aparecerem.
- **Definição de pronto** específica da tarefa.

Se um critério for ambíguo, o Claude Code refina **antes** de o executor começar. Dúvida durante o
loop vira uma pergunta ao usuário; não vire adivinhação silenciosa.

## Quality gates

Rode o gate mais barato primeiro e o mais caro nos milestones:

1. build/compilação;
2. testes unitários;
3. lint/regras estruturais;
4. testes de integração/UI;
5. acceptance da spec (ponta a ponta);
6. verificação manual (quando inevitável).

Divisão de responsabilidade:

- **Executor**: roda o gate barato a cada passo e anexa a saída ao `progress.md`/PR.
- **Claude Code**: reexecuta o gate no diff antes de aprovar e o **gate completo** antes do
  merge. Se não puder rodar no ambiente, registra o motivo e a evidência substituta.

**Nunca declare "pronto" sem ter rodado o que dava para rodar.** Teste instável (flaky) não se
ignora: corrige-se ou marca-se explicitamente como instável, com justificativa.

Para mudanças de UI/aparelho, inclua um roteiro de verificação (o que tocar, o que deve aparecer)
e colete print/vídeo. O revisor humano é a última instância quando o critério é visual.

## Commits

- Um commit por passo lógico, com mensagem no padrão do projeto (ex.: Conventional Commits).
- Corpo opcional: link da spec/issue, o que foi verificado e como.
- Nunca misture refatoração de arrumação com a feature do passo.
- Não commite artefatos gerados (build, APK, cache, segredos, arquivos de versão automáticos) —
  confira o `.gitignore` antes.
- O commit deve deixar o repositório **construível e com os gates verdes**.

## Git Flow e PRs

- `main` = produção/estável; recebe merge de `develop` (release) ou hotfix.
- `develop` = integração; recebe as features/fixes.
- Cada issue/task abre uma **branch nova a partir de `develop`**, com nome no padrão do repo e
  referência à issue:
  - `feat/<issue>-slug`
  - `fix/<issue>-slug`
  - `chore/...`, `docs/...`, `refactor/...`
- O executor implementa na branch, commita por passo e abre um **PR da branch para `develop`**.
- O PR deve conter: link da issue/spec, resumo da mudança, critérios de aceite, evidência dos
  testes (comandos e resultados), prints/vídeos quando for UI, riscos e não-escopo.
- O Claude Code revisa o PR. Com CI verde, critérios atendidos e revisão aprovada, faz o merge em
  `develop` e remove a branch.
- Se rejeitado, o executor corrige **na mesma branch/PR** (novos commits) e o PR volta para
  revisão — não se abre outro PR para a mesma issue.
- `main` só recebe um **PR de `develop` para `main`** (release), nos milestones, com
  changelog/tag. Não abra PR de feature direto para `main`.
- Hotfix: branch a partir de `main`, PR para `main` e, depois, back-merge `main` → `develop`.
- **Conflitos no PR:** o Claude Code revisa e resolve os conflitos com a base. Entende os dois
  lados, preserva o comportamento conforme a spec, resolve o merge, roda os gates novamente e
  atualiza o PR. O executor não deve "chutar" a resolução nem descartar mudanças para fazer o
  conflito sumir.
- Nunca commite direto em `develop` ou `main`; nunca force-push em branch compartilhada; nunca
  merge sem CI verde e revisão.

## Revisão

O Claude Code atua em **milestones** (não em cada linha) e no fechamento:

- Compara o diff e o comportamento com **cada critério de aceite**.
- Verifica se os testes realmente provam o critério (não só se "passaram").
- Reexecuta os gates por conta própria quando a evidência for fraca ou o diff tocar áreas
  sensíveis.
- Classifica o feedback: **bloqueante** (impede o pronto) vs **melhoria** (pode virar follow-up).
- Devolve feedback específico e acionável, não "está ruim": arquivo, linha, comportamento
  esperado, critério violado.
- Só declara pronto quando a Definição de Pronto for cumprida.

O revisor não reescreve a implementação no lugar do executor; ele aponta o problema e o critério,
e o executor corrige. Se o revisor precisar mexer no código para destravar, essa mudança passa por
uma revisão separada — nunca é autoaprovada.

### Subagente revisor de PR (skill `pr-reviewer`, embutida nesta skill) — obrigatório

A skill `pr-reviewer` **faz parte desta skill**: está em `<skill>/pr-reviewer/` (SKILL.md,
`scripts/` e `references/`; origem:
[SpillwaveSolutions/pr-reviewer-skill](https://github.com/SpillwaveSolutions/pr-reviewer-skill/blob/main/SKILL.md)).
Usar o workflow-claude **implica** usar a pr-reviewer em todo PR: não existe revisão "de cabeça"
pelo orquestrador, nem merge sem o parecer do subagente.

Instale uma vez por projeto (item 2 do checklist obrigatório):
`mkdir -p .claude/skills && cp -r <skill>/pr-reviewer .claude/skills/pr-reviewer`.

**Sempre que um executor DeepSeek abrir (ou atualizar) um PR**, o Claude Code sobe um
**subagente Claude dedicado à revisão** (ferramenta `Agent`), que usa a skill `pr-reviewer`
instalada em `.claude/skills/pr-reviewer/`. O orquestrador não revisa "de cabeça": ele delega a
revisão sistemática ao subagente e decide com base no parecer.

Por que um subagente separado:
- **Contexto limpo:** o revisor lê só o PR, a spec e os testes — sem o viés de quem escreveu a
  spec e acompanhou a implementação.
- **Critério uniforme:** a skill aplica sempre o mesmo checklist (`references/review_criteria.md`:
  funcionalidade, legibilidade, estilo, performance, segurança, testes, qualidade do PR).
- **Rastro:** o parecer fica em arquivos (`review.md`, `human.md`, `inline.md`) e no PR.

Como disparar (prompt mínimo do subagente):

```text
Use a skill pr-reviewer (.claude/skills/pr-reviewer/SKILL.md) para revisar
<URL do PR>. Contexto do projeto: spec em specs/tasks/<Txx>-*.md, critérios de aceite em
tests/acceptance/test_<txx>_*.py, regras em CLAUDE.md/AGENTS.md.
1. python .claude/skills/pr-reviewer/scripts/fetch_pr_data.py <URL> --output-dir <scratchpad> --no-clone
2. Analise o diff contra a skill E contra a spec (cada critério de aceite, escopo permitido,
   segredos, testes que provam o comportamento).
3. Gere os arquivos com generate_review_files.py (findings JSON com blockers/important/nits).
4. NÃO aprove nem poste nada; NÃO altere código. Devolva: decisão sugerida
   (approve | request_changes), blockers com arquivo:linha e o caminho do human.md.
```

Regras:
- O subagente **não posta, não aprova e não faz merge**: o "aprovar/mergear" continua sendo do
  orquestrador. Como o executor abre o PR com a mesma conta do dono, `gh pr review --approve`
  falha (o GitHub não deixa aprovar o próprio PR); por isso o orquestrador publica o parecer como
  **comentário** (`gh pr comment <n> --body-file human.md`) e, se houver bloqueantes, usa o fluxo
  de "mudanças solicitadas" do projeto (comentário na issue + label `changes-requested` + nova
  sessão do executor).
- O orquestrador **reexecuta os gates** e confere os blockers do parecer antes de decidir: o
  parecer do subagente é evidência, não veredito automático.
- Blockers → devolvidos ao executor com arquivo, linha e critério. Nits/sugestões → podem virar
  follow-up registrado na issue.
- Rode um subagente por PR (sequencialmente, como os executores); ele usa `--no-clone` para não
  mexer na árvore de trabalho do runner.

## Painel HTML de acompanhamento dos agentes — obrigatório

**O orquestrador DEVE gerar este painel e entregá-lo ao usuário.** É assim que o usuário acompanha
o andamento dos agentes sem perguntar no chat. Concretamente, antes de despachar o primeiro
executor:

1. copie `scripts/agent_dashboard.*` para `tools/` do projeto (se ainda não estiverem lá);
2. **inicie o servidor em segundo plano** (`python tools/agent_dashboard.py --no-browser --port <porta>`);
3. confirme que responde (`curl -s http://127.0.0.1:<porta>/api/status`);
4. **diga ao usuário a URL** (`http://127.0.0.1:<porta>`) e o que ele vai ver lá;
5. mantenha-o rodando enquanto houver tasks: se o processo cair, suba de novo e avise.

Com mais de um projeto em andamento, use uma porta por projeto (8765, 8766, ...) e liste todas as
URLs ao usuário. Copiar os arquivos sem iniciar o servidor e sem avisar o usuário **não cumpre**
este passo.

O painel **já vem pronto nesta skill**: `scripts/agent_dashboard.py` (servidor só de leitura,
biblioteca padrão, escuta em `127.0.0.1`) + `scripts/agent_dashboard.html`. **Não escreva nem
reescreva o painel:** copie os dois arquivos e rode. Isso não gasta tokens com código de UI.

```bash
# uma vez por projeto (os dois arquivos precisam ficar na mesma pasta)
mkdir -p tools && cp <skill>/scripts/agent_dashboard.* tools/

# na raiz do repositório; abre http://127.0.0.1:8765
python tools/agent_dashboard.py
python tools/agent_dashboard.py --runner-logs <pasta-extra> --no-browser --port 8765
```

Se o projeto usar outro layout, ajuste por flag (sem editar o código): `--root`, `--specs`
(padrão `specs/tasks`), `--done` (`specs/done`), `--state` (`.agent/state`), `--logs`
(`.agent/logs`), `--issues` (`specs/issues.json`).

O que o painel mostra, atualizando sozinho a cada 3 s:
- **Abre na aba "Executando"** (o que está rodando agora); abas para todas, correção,
  pendentes, concluídas e **Issues GitHub** (abertas/fechadas, labels; via `gh issue list`
  com cache de 60 s). Clicar numa issue mostra ela **inteira no próprio painel**: corpo em
  markdown renderizado e todos os comentários (`gh issue view`), sem ir ao GitHub.
- **Ficha por task:** status, barra de progresso, **etapa atual**, minitasks
  (feitas/pendentes), próximo passo ("como vai fazer"), revisões pedidas, resumo da última
  sessão, link e estado da issue, sessões, tokens e **custo em US$** (campo `cost` dos eventos
  `step_finish` do opencode; total geral no topo).
- **Atividade ao vivo** do agente (eventos do `opencode run --format json`): arquivos
  lidos/editados, comandos (testes, lint, commit, push) com o resultado dos testes e mensagens,
  em ordem cronológica, **mais recente embaixo** e com rolagem automática.
- **Log do runner** da task selecionada.

Formato que ele lê (o fluxo desta skill já produz): `specs/tasks/Txx-*.md` com front matter
(`id`, `title`, `branch`, `depends_on`) e `## Subtarefas`; `.agent/state/Txx.md` com
`## Subtarefas`, `## Revisões`, `## Última sessão`, `## Próximo passo`;
`.agent/logs/Txx/session-N.jsonl`; `specs/done/Txx`; `specs/issues.json` (`{"Txx": número}`).
Ao disparar um runner, grave a saída em `.agent/logs/runner-Txx.log` para o painel encontrá-la.
O painel nunca executa ações nem expõe segredos (não lê `.env`).

## Definição de Pronto (DoD)

- [ ] Todos os critérios de aceite da spec passam, com evidência.
- [ ] Gates verdes (build, testes, lint, acceptance), reexecutados pelo orquestrador.
- [ ] Nenhuma regressão conhecida; comportamento anterior preservado.
- [ ] Mudanças commitadas, `progress.md` e `handoff.md` atualizados.
- [ ] PR da branch para `develop` revisado, CI verde e mergeado; branch removida.
- [ ] Conflitos do PR resolvidos pelo Claude Code, com os gates rodados de novo.
- [ ] Release `develop` → `main` (PR) quando o milestone exigir.
- [ ] Documentação/changelog atualizados quando o comportamento muda.
- [ ] Parecer do subagente `pr-reviewer` registrado no PR.
- [ ] `specs/done/Txx` criado e o painel mostrando a task como concluída.

## Paralelismo com vários executores

- Particione por **arquivos/áreas não sobrepostas**; evite dois agentes no mesmo arquivo.
- Use branches/worktrees isoladas; sincronize com a base antes de integrar.
- Cada executor commita os próprios passos; o **Claude Code integra** e roda o gate completo antes
  do merge.
- Conflito: o Claude Code resolve, roda os gates de novo e revisa o conjunto; não "empurra" o
  conflito para frente.
- O progresso de cada agente vai para o mesmo `progress.md` (ou um por agente, consolidado pelo
  orquestrador), sempre append-only.
- Limitador de concorrência no script (ex.: `max_parallel = 2`) para não estourar CPU, disco e
  cota de API.

## Parada e escalonamento

O loop **não** é infinito. Pare e escale quando:

- a spec está ambígua ou contraditória (o Claude Code precisa decidir);
- falta acesso/credencial/dependência externa;
- o mesmo teste falha após N tentativas de correção (registre o que tentou);
- o passo revelou um trabalho muito maior que o previsto (replaneje a spec);
- o orçamento de iterações, tempo ou custo estourou.

Ao escalar, entregue: o objetivo, o que já passou, o ponto exato do bloqueio, as opções e a
recomendação. Nunca fique em silêncio repetindo o mesmo erro.

## Anti-padrões

- Aceitar o "pronto" do executor sem rodar o teste que prova o critério.
- Deixar o executor (DeepSeek) aprovar o próprio trabalho.
- Commit gigante com várias tasks; ou commit de árvore vermelha.
- Spec vaga ("melhorar o app") sem critério observável.
- Loop infinito sem limite nem escalonamento.
- Script que dá `--dangerously-skip-permissions` ou push em `main` para "andar mais rápido".
- Scope creep: aproveitar o passo para "já que estou aqui...".
- Ignorar teste flaky em vez de corrigi-lo/registrá-lo.
- Mudar a spec no meio sem registrar e sem o orquestrador aprovar.
- Orquestrador virar executor e implementar a feature "ele mesmo" para economizar uma volta.
- Despachar executores sem o painel HTML rodando e sem ter enviado a URL ao usuário.
- Mergear PR sem o parecer do subagente `pr-reviewer` (ou revisar "de cabeça" no lugar dele).

## Templates

### Plano do orquestrador (tarefas grandes)

```markdown
# Plano — <título da tarefa>

## Objetivo
<resultado observável + critérios de aceite em alto nível>

## Motivação
<problema atual, por que agora, benefício esperado, alternativas consideradas e trade-offs>

## Impacto
- Muda: <áreas, arquivos, dados, APIs, UX, performance, compatibilidade>
- Pode quebrar: <riscos>
- Custo/esforço: <estimativa>
- Rollback: <como reverter>
- Não-escopo: <o que fica de fora>

## Fases e tasks
1. <fase/milestone> — <tasks> — <como validar>
2. ...

## Verificação
- <gate/teste/evidência por critério e quem executa>

## Premissas, dúvidas e decisões pendentes
- ...
```

### spec.md

```markdown
# <Título da task>

## Objetivo
<uma frase>

## Contexto e restrições
- ...

## Escopo
- ...

## Não-escopo
- ...

## Critérios de aceite
1. [ ] <observável> — verificação: `<comando>` / <teste> / <roteiro>
2. [ ] ...

## Plano de testes
- `<comando de build>`
- `<comando de teste>`
- `<acceptance/manual>`

## Riscos e dependências
- ...

## Definição de pronto
- ...
```

### progress.md

```markdown
## <data> — passo <n>: <resumo>
- Commit: `<hash>`
- Mudança: ...
- Testes: `<comando>` → PASS/FAIL (<evidência>)
- Decisões: ...
- Bloqueios: ...
- Próximo passo: ...
```

### handoff.md (estado para a próxima sessão do executor)

```markdown
# Handoff — issue #<n>

- Spec: `specs/<slug>/spec.md`
- Branch/PR: `<branch>` / <url do PR>
- Último commit: `<hash>`
- Critérios atendidos: <lista>
- Feedback pendente: <itens exatos, com arquivo/linha>
- Próximo passo: <uma frase>
- Bloqueios: <nenhum | descrição>
- Gates: <último comando e resultado>
```

### Prompt de despacho (gerado pelo Claude Code para o `opencode run`)

```markdown
Você é o executor DeepSeek deste loop. Implemente a issue abaixo seguindo o ciclo spec-driven.
Leia, nesta ordem: `specs/<slug>/spec.md`, `specs/<slug>/handoff.md`,
`specs/<slug>/progress.md`, `git status` e o diff do PR.

Issue: <url>
Branch: <branch> (crie a partir de `develop` se ainda não existir)
Gates obrigatórios: `<comando quick>` a cada passo; `<comando full>` antes de abrir o PR.

Regras:
- menor passo verificável, um commit por passo, mensagem Conventional Commits com link da spec;
- nunca commitar com gate vermelho; nunca commitar artefatos gerados;
- atualizar `progress.md` e `handoff.md` a cada passo (append-only);
- não declarar pronto e não fechar a issue: entregue o PR para o orquestrador revisar;
- se faltar informação, pare e escreva o bloqueio no `handoff.md` em vez de adivinhar.

Ao terminar, responda com: branch, PR, commits, comandos de teste executados e resultado.
```

### Prompt de revisão (Claude Code)

```markdown
Revise a entrega da issue <url> para `develop`.
Leia a spec, o `progress.md`, o `handoff.md`, `gh pr diff <n>` e os logs do loop.
Reexecute `<gate quick>` e, se o diff tocar <áreas sensíveis>, `<gate full>`.
Para cada critério de aceite, dê veredito com a evidência (comando, saída, teste).
Responda no schema: decision (approved|changes_requested|blocked), critérios, bloqueantes,
follow-ups e `next_prompt` acionável para o executor.
Não implemente a correção você mesmo.
```

### verdict.schema.json

```json
{
  "type": "object",
  "required": ["decision", "criteria"],
  "properties": {
    "decision": { "enum": ["approved", "changes_requested", "blocked"] },
    "criteria": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "status"],
        "properties": {
          "id": { "type": "integer" },
          "status": { "enum": ["pass", "fail"] },
          "evidence": { "type": "string" }
        }
      }
    },
    "blocking": { "type": "array", "items": { "type": "string" } },
    "followups": { "type": "array", "items": { "type": "string" } },
    "next_prompt": { "type": "string" }
  }
}
```

### Commit

```
tipo(escopo): resumo no imperativo

Spec: specs/<slug>/spec.md
Verificado: <comando de teste> (PASS)
```

### Parecer do revisor

```markdown
## Revisão — <data>
- Critérios: 1 ✅, 2 ✅, 3 ❌ (<motivo>)
- Gates reexecutados: `<comando>` → PASS
- Bloqueantes: ...
- Melhorias/follow-ups: ...
- Decisão: aprovado / devolver para correção
```

## Checklist rápido do loop

- [ ] Para tarefa grande/complexa: plano detalhado (objetivo, motivação, impacto) aprovado.
- [ ] Spec escrita e critérios verificáveis.
- [ ] Issue criada e `loop-manager` configurado (repo, labels, modelos, gates, timeouts).
- [ ] Script testado em dry-run (fila, retomada, detecção de travamento).
- [ ] Menor próximo passo escolhido e despachado com prompt + `handoff.md`.
- [ ] Implementação + teste do passo pelo executor.
- [ ] Gates rodados; verde antes do commit.
- [ ] Commit pequeno com referência à spec e `progress.md` atualizado.
- [ ] Claude Code revisou diff + evidência contra cada critério.
- [ ] Conflitos resolvidos pelo orquestrador, gates rodados de novo.
- [ ] Só encerrou com todos os critérios + aprovação.
```
