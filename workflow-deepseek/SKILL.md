---
name: workflow-deepseek
description: >-
  Workflow de desenvolvimento em loop spec-driven para agentes DeepSeek: um agente
  orquestrador (DeepSeek V4.1 Flash, thinking máximo) planeja, abre issues no GitHub com spec e
  critérios de aceite, despacha para agentes executores (terminais OpenCode com DeepSeek V4.1
  Flash, thinking baixo), revisa cada entrega e devolve para correção quando necessário; o loop
  só termina quando todos os critérios de aceite passam e o orquestrador aprova. O orquestrador
  também cria e opera um script gerenciador de loops no computador, resiliente a quedas de
  internet/processo, que monitora logs, erros e loops travados. Use esta skill sempre que o
  usuário pedir para implementar algo de forma autônoma ou em loop, mencionar "spec driven",
  "orquestrador", "agente executor", "revisor/planejador", "agentes implementando", "loop até
  concluir", "commit a cada passo", "testes a cada passo", "task em loop", ou quando houver um
  backlog/roadmap que precisa ser executado com qualidade, rastreabilidade e commits pequenos.
  Inclui o papel do orquestrador de explicar planos de tarefas grandes e complexas com objetivo,
  motivação e impacto antes de iniciar a implementação.
---

# Spec-Driven Agent Loop

Um workflow para levar uma tarefa do "pedido" até o "pronto" com **um revisor/planejador**,
**agentes implementadores** e um **loop que só termina quando os objetivos são alcançados**.

A ideia central: a spec é o contrato. Cada volta do loop entrega o **menor incremento
verificável**, roda os testes na hora e faz commit. Nada é considerado pronto por opinião —
só por evidência (teste, comando, aceite do revisor).

## Quando usar

- Implementar uma feature, correção ou migração que precisa de várias etapas.
- Executar um backlog/roadmap com qualidade e histórico rastreável.
- Quando várias sessões/agentes vão trabalhar no mesmo projeto.
- Quando o usuário quer autonomia ("faça até terminar"), mas com pontos de controle.

Não use para uma alteração trivial de um arquivo que você já sabe fazer e verificar de imediato;
aí o custo do ritual é maior que o ganho.

## Arquitetura de dois papéis (DeepSeek)

Esta skill é feita para uma arquitetura com **dois papéis**, rodando com modelos DeepSeek:

### 1. Agente orquestrador

- É o agente que recebe esta skill — o cérebro e o dono do processo.
- Modelo: **DeepSeek V4.1 Flash** com **thinking máximo**.
- Planeja as tarefas e as divide em **issues do GitHub**, cada uma com spec, critérios de
  aceite, plano de testes e não-escopo.
- Mantém a fila de issues, despacha para os executores, revisa cada entrega e aprova ou devolve
  para correção.
- É a autoridade de "pronto": só ele fecha a issue e decide que o loop terminou.
- **Revisa e resolve os conflitos do PR** com a base (`develop`): entende os dois lados,
  preserva o comportamento correto conforme a spec, resolve o merge, roda os gates de novo e
  reenvia/atualiza o PR para revisão. Conflito não é resolvido "no chute" nem descartando
  mudanças sem análise.
- Cria e opera o **script gerenciador de loops** no computador (seção própria abaixo):
  resiliência a queda de internet/processo, monitoramento de logs, detecção de loop travado e
  reescalonamento.
- Pode ser uma única sessão/agente durante todo o fluxo; é ele quem mantém o estado global.

### 2. Agentes executores

- São **outros terminais/sessões do OpenCode**, com **DeepSeek V4.1 Flash** e **thinking baixo**
  (não precisam de thinking alto: o orquestrador é quem revisa).
- Recebem uma issue/task do orquestrador e executam o loop spec-driven: menor passo →
  implementar → rodar testes/gates → commit → registrar progresso.
- Entregam o resultado ao orquestrador para avaliação.
- Se o orquestrador rejeitar, recebem o feedback específico, corrigem e entregam de novo. Fica
  nesse ciclo até a aprovação.
- **A cada tarefa terminada, o orquestrador cria uma nova sessão** para o executor, passando o
  estado atualizado da tarefa (spec, `progress.md`, issue, branch/PR, últimos testes). O novo
  agente continua sabendo exatamente o andamento — nunca recomeça do zero.
- O executor não revisa nem aprova o próprio trabalho; a autoridade de "pronto" é do
  orquestrador.

### Fluxo

```
orquestrador: planeja → abre issue(s) no GitHub → despacha para o executor
executor:     cria uma branch nova a partir de develop
              → loop spec-driven (implementa/testa/commita por passo)
              → abre um PR da branch para develop → entrega o resultado
orquestrador: revisa o PR e os critérios de aceite
              ├─ aprovado  → merge do PR em develop (CI verde), fecha a issue
              └─ rejeitado → devolve feedback → executor corrige na mesma branch/PR
                             → entrega de novo → revisa...
release:      o orquestrador/integrador abre o PR develop → main (Git Flow)
              nos milestones/releases, depois de develop estável
```

O loop só termina quando **todos os critérios de aceite** passam e o **orquestrador aprova**.
O orquestrador é quem garante que o executor não "declare pronto" sem evidência.

## Agente orquestrador: como planejar tarefas grandes

Quando a tarefa é **grande ou complexa** (várias áreas, arquitetura, migração, muitos arquivos
ou agentes, prazo e risco altos), o orquestrador não deve começar a implementar nem mandar
implementar de imediato. Antes de iniciar o loop, ele **explica o plano de forma detalhada e
bem explicada**, para que o usuário e os demais agentes entendam não só o "o quê", mas o
"porquê" e as consequências.

O plano deve cobrir, no mínimo:

- **Objetivo:** o resultado observável que se quer alcançar e os critérios de aceite. Deixe
  claro o que estará diferente no fim e como saberemos que deu certo.
- **Motivação:** por que fazer isso agora, qual problema real resolve, o que acontece se não
  for feito, quais alternativas foram consideradas e por que este caminho foi escolhido. O
  "porquê" evita que o plano pareça uma lista arbitrária de tarefas.
- **Impacto:** o que muda no produto e no código (áreas/arquivos, dados, APIs, UX, performance,
  compatibilidade, dependências), o que pode quebrar, o custo/esforço aproximado, os riscos e
  como reverter. Impacto inclui também o que **não** será afetado (não-escopo).
- **Decomposição:** fases/milestones, tasks, ordem, dependências e pontos de parada. Mostre
  como cada fase aproxima do objetivo e o que pode ser entregue/validado antes da próxima.
- **Verificação:** quais gates, testes, evidências e revisões provam cada critério, e em que
  momento serão rodados.
- **Premissas e dúvidas:** o que foi assumido, o que precisa ser confirmado e quais decisões
  dependem do usuário. Pergunte em vez de adivinhar; ambiguidade não resolvida vira retrabalho.

O plano deve ser compreensível para quem não participou do contexto: explique o "porquê" antes
do "como", use exemplos concretos e, quando ajudar, um diagrama/fluxo simples. O usuário ou o
revisor precisa poder **aprovar, ajustar ou rejeitar o plano antes de o loop começar**.

O nível de detalhe cresce com o tamanho, o risco e o número de agentes. Para uma tarefa pequena
e clara, um plano curto e direto basta; para uma tarefa grande, um plano raso é um risco tão
grande quanto não planejar.

## Artefatos (o contrato)

```
specs/<slug>/
├── spec.md       # objetivo, escopo, critérios de aceite e plano de testes
├── progress.md   # log append-only de passos, commits, testes e decisões
└── review.md     # parecer do revisor (opcional; pode ficar no progress.md)
```

O `spec.md` é a fonte da verdade. O `progress.md` é a caixa-preta do loop: qualquer agente que
entrar no meio entende o que já foi feito, o que passou, o que falhou e por quê.

## O ciclo

```
enquanto não estiver pronto:
  1. PLANEJAR   → escolher o menor próximo passo que aproxima do critério de aceite
  2. IMPLEMENTAR→ fazer a mudança (código, teste, doc)
  3. VERIFICAR  → rodar os gates/testes do projeto
  4. SE VERMELHO→ corrigir antes de qualquer commit; não avançar
  5. COMMITAR   → um commit pequeno e lógico, referenciando a spec
  6. REGISTRAR  → anexar ao progress.md (passo, commit, resultado dos testes)
  7. REVISAR    → em milestones (ou no fim), o revisor compara com a spec
  8. DECIDIR    → se algum critério falhou, o revisor devolve com feedback específico
pronto = todos os critérios de aceite passam E o revisor aprova
```

Regras do ciclo:

- **Um passo = um commit.** O commit é a unidade de revisão e de rollback.
- **Teste faz parte do passo**, não é uma etapa posterior. Se não há teste para o comportamento,
  crie o teste (ou defina a evidência manual) antes de dizer que o passo terminou.
- **Passo pequeno e reversível.** Se o passo não cabe em uma frase ("adiciona X", "corrige Y"),
  ele ainda não está decomposto o suficiente.
- **Nunca commitar árvore vermelha.** Se o gate falhar, corrija e rode de novo; o commit só sai
  com evidência verde.
- **O loop é finito.** Tenha um limite de iterações/tempo e uma condição de escalonamento
  (ver "Parada e escalonamento").

## Sessões, estado e continuidade

O orquestrador **não reutiliza a conversa do executor** de uma tarefa para outra. A cada tarefa
terminada (ou a cada nova tentativa), ele abre uma **nova sessão** para o executor — mas com o
estado da tarefa atualizado, para o novo agente saber exatamente onde parou.

Antes de encerrar a sessão, o executor/orquestrador deve deixar registrado:

- a issue do GitHub (número/URL) e a spec (`specs/<slug>/spec.md`);
- o `progress.md` com o último passo, commit, testes e decisões;
- o branch/PR/worktree em uso e o que já foi mergeado;
- o resultado da última revisão: aprovado, ou o feedback exato do que falta;
- o próximo passo concreto e qualquer bloqueio.

O novo executor começa lendo esses artefatos e o `git status`, confirma o estado e continua do
ponto exato. **Nada de "recomeçar do zero" e nada de depender da memória do chat anterior.** O
orquestrador é a fonte da verdade; o estado precisa viver fora do agente (issue, repositório,
`progress.md` e o estado do script gerenciador) para sobreviver a quedas.

## Script gerenciador de loops (loop-manager)

É dever do **agente orquestrador** criar e operar um **script que roda no computador** (fora do
agente) e gerencia os loops. O script é a infraestrutura do workflow: ele mantém a fila, inicia
as sessões dos executores, entrega os resultados para revisão do orquestrador, reinicia o que
cair e vigia erros e travamentos.

O script deve ser **robusto o suficiente para sobreviver a queda de internet, processo morto e
falha do próprio agente**, sem perder o estado nem duplicar tarefas. Requisitos mínimos:

### Fila e despacho

- Ler as **issues do GitHub** (por label/assignee) e manter uma fila persistente; uma issue =
  uma task.
- Evitar despachar a mesma issue duas vezes (idempotência por issue + passo).
- Serializar tarefas que mexem nos mesmos arquivos/branch; permitir concorrência só quando as
  áreas não se sobrepõem.
- Iniciar uma sessão de executor (OpenCode CLI) com um prompt que contenha a issue, a spec, o
  `progress.md` e o próximo passo; usar **DeepSeek V4.1 Flash** com **thinking baixo** no
  executor.
- Ao terminar, entregar o resultado ao **orquestrador** (DeepSeek V4.1 Flash, **thinking
  máximo**) para revisão. Se aprovado, fechar a issue e seguir; se rejeitado, reenfileirar com o
  feedback e abrir uma nova sessão para o executor corrigir.

### Resiliência e recuperação

- Persistir o estado (SQLite/JSON) com **escrita atômica** e lock; cada transição deve ser
  idempotente.
- Detectar processo morto, sessão travada, timeout e perda de rede; **reiniciar** a sessão ou o
  agente com backoff exponencial e limite de tentativas.
- Retomar do último checkpoint (issue, passo, commit, branch/PR) em vez de refazer tudo.
- Se o próprio orquestrador cair, o script (ou um supervisor/watchdog) deve poder reiniciá-lo e
  recarregar o estado.
- Usar **leases/heartbeats** para saber se um executor ainda está vivo; leases vencidos podem ser
  recuperados com segurança.
- Nunca deixar uma task em estado "meio-feito": registre a transição antes de agir e reconcilie
  ao reiniciar.

### Monitor de logs e erros

- Acompanhar (tail) os logs dos executores e do orquestrador.
- Classificar o erro: falha de teste/build (o executor corrige), erro de infraestrutura/rede
  (o script reinicia), crash do agente (o script reabre a sessão) ou bloqueio de negócio (escala
  para o orquestrador/usuário).
- Ao encontrar erro, **chamar o orquestrador** com o trecho relevante do log e o contexto da
  task para diagnosticar e decidir a correção; deduplicar erros repetidos e aplicar cooldown
  para não entrar em loop de mensagens.
- Registrar cada erro, decisão e ação tomada no log estruturado e no `progress.md`.

### Monitor de tempo e loops travados

- Definir deadline por task e por passo e acompanhar o **heartbeat/progresso** (novo commit,
  `progress.md`, atividade no log).
- Se não houver progresso por X minutos, marcar como **travado**; tentar um nudge/restart; se
  continuar, escalar ao orquestrador/usuário com um resumo do que estava fazendo.
- Medir iterações, tempo total, retries e tarefas concluídas; expor isso em um comando de status
  ou dashboard simples.
- O loop nunca pode ficar rodando indefinidamente sem supervisão: sempre há timeout, detecção de
  travamento e escalonamento.

### Observabilidade, segurança e configuração

- Logs estruturados, códigos de saída claros e um comando de **status** (fila, task atual,
  última revisão, erros, tempos).
- Não logar segredos/tokens; usar variáveis de ambiente; princípio do menor privilégio; nunca
  force-push.
- Configurável por ambiente/arquivo: repositório, labels, IDs dos modelos (orquestrador com
  thinking máximo; executor com thinking baixo), comandos de gate, timeouts, concorrência e
  limites de retry.
- Ter um modo **dry-run** e testes do próprio script (máquina de estados, retomada, detecção de
  travamento) antes de confiar nele em produção.
- Versionar o script no repositório (ou em um repositório de infra) e documentar como iniciar,
  parar, inspecionar e recuperar.

Um esqueleto de referência (a implementação real fica a cargo do orquestrador, adaptada ao
projeto):

```
while True:
    issue = queue.next_ready()                  # idempotente, persistida
    state = load_state(issue)                   # checkpoint: spec, progress, commit, PR
    session = start_executor(issue, state)      # OpenCode + DeepSeek Flash, thinking baixo
    result = wait_with_heartbeat(session,       # monitora tempo/log
                                 timeout=task_timeout)
    if crashed_or_stuck(result):
        restart_or_escalate(session, issue, logs=tail(session))
        continue
    verdict = ask_orchestrator_review(issue, result)   # thinking máximo
    if verdict.approved:
        close_issue(issue)
        mark_done(issue)
    else:
        save_feedback(issue, verdict.feedback)
        requeue(issue)                          # nova sessão com estado + feedback
```

## Spec: o padrão de qualidade

Uma spec ruim produz um loop infinito. Uma spec boa produz um loop curto.

Cada critério de aceite precisa ser **observável e testável**:

- Comando + saída esperada, ou
- Um teste que falha antes e passa depois, ou
- Para UI/subjetivo: um roteiro manual explícito + evidência (print/vídeo) e quem valida.

Inclua:

- **Objetivo** em uma frase.
- **Contexto** e restrições (plataforma, compatibilidade, orçamento, o que não pode quebrar).
- **Escopo** e **não-escopo** (o não-escopo evita o loop crescer sem controle).
- **Critérios de aceite** numerados, verificáveis.
- **Plano de testes** com os comandos reais que o implementador deve rodar.
- **Riscos/dependências** e o que fazer se aparecerem.
- **Definição de pronto** específica da tarefa.

Se um critério for ambíguo, o planejador refina **antes** de o implementador começar. Dúvida
durante o loop vira uma pergunta ao revisor/usuário; não vire adivinhação silenciosa.

## Quality gates

Rode o gate mais barato primeiro e o mais caro nos milestones:

1. build/compilação;
2. testes unitários;
3. lint/regras estruturais;
4. testes de integração/UI;
5. acceptance da spec (ponta a ponta);
6. verificação manual (quando inevitável).

Se um gate não puder rodar no ambiente, registre o motivo e a evidência substituta. **Nunca
declare "pronto" sem ter rodado o que dava para rodar.** Teste instável (flaky) não se ignora:
corrige-se ou se marca explicitamente como instável, com justificativa.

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

A organização do GitHub segue **Git Flow**, com os padrões já estabelecidos no repositório:

- `main` = produção/estável; recebe merge de `develop` (release) ou hotfix.
- `develop` = integração; recebe as features/fixes.
- Cada issue/task abre uma **branch nova a partir de `develop`**, com nome no padrão do repo e
  referência à issue:
  - `feat/<issue>-slug`
  - `fix/<issue>-slug`
  - `chore/...`, `docs/...`, `refactor/...`
- O executor implementa na branch, faz os commits por passo e abre um **PR da branch para
  `develop`**.
- O PR deve conter: link da issue/spec, resumo da mudança, critérios de aceite, evidência dos
  testes (comandos e resultados), prints/vídeos quando for UI, riscos e não-escopo.
- O orquestrador revisa o PR. Com CI verde, critérios de aceite atendidos e revisão aprovada, o
  PR é mergeado em `develop` e a branch é removida.
- Se rejeitado, o executor corrige **na mesma branch/PR** (novos commits) e o PR volta para
  revisão — não se abre outro PR para a mesma issue.
- `main` só recebe um **PR de `develop` para `main`** (release), feito pelo
  orquestrador/integrador nos milestones, com changelog/tag. Não abra PR de feature direto para
  `main`.
- Hotfix: branch a partir de `main`, PR para `main` e, depois, back-merge `main` → `develop`
  (padrão Git Flow).
- **Conflitos no PR:** o **orquestrador** é quem revisa e resolve os conflitos com a base. Ele
  entende os dois lados, preserva o comportamento correto conforme a spec, resolve o merge, roda
  os gates novamente e atualiza o PR para a revisão final. O executor não deve "chutar" a
  resolução nem descartar mudanças para fazer o conflito sumir.
- Nunca commite direto em `develop` ou `main`; nunca faça force-push em branch compartilhada;
  nunca merge sem CI verde e revisão.

## Revisão

O revisor/planejador atua em **milestones** (não em cada linha) e no fechamento:

- Compara o diff e o comportamento com **cada critério de aceite**.
- Verifica se os testes realmente provam o critério (não só se "passaram").
- Classifica o feedback: **bloqueante** (impede o pronto) vs **melhoria** (pode virar follow-up).
- Devolve feedback específico e acionável, não "está ruim".
- Só declara pronto quando a Definição de Pronto for cumprida.

O revisor não deve reescrever a implementação no lugar do implementador; ele aponta o problema
e o critério, e o implementador corrige.

## Definição de Pronto (DoD)

- [ ] Todos os critérios de aceite da spec passam, com evidência.
- [ ] Gates verdes (build, testes, lint, acceptance).
- [ ] Nenhuma regressão conhecida; comportamento anterior preservado.
- [ ] Mudanças commitadas, `progress.md` atualizado.
- [ ] PR da branch para `develop` revisado, CI verde e mergeado; branch removida.
- [ ] Conflitos do PR resolvidos pelo orquestrador, com os gates rodados de novo.
- [ ] Release `develop` → `main` (PR) quando o milestone exigir.
- [ ] Documentação/changelog atualizados quando o comportamento muda.
- [ ] Parecer do revisor registrado.

## Paralelismo com vários agentes

- Particione por **arquivos/áreas não sobrepostas**; evite dois agentes no mesmo arquivo.
- Use branches/worktrees isolados; sincronize com a base antes de integrar.
- Cada agente commita os próprios passos; um **integrador** roda o gate completo e revisa o
  conjunto antes do merge.
- Conflito: o integrador resolve, roda os gates de novo e submete à revisão; não "empurra" o
  conflito para frente.
- O progresso de cada agente vai para o mesmo `progress.md` (ou um por agente, consolidado pelo
  integrador), sempre append-only.

## Parada e escalonamento

O loop **não** é infinito. Pare e escale quando:

- a spec está ambígua ou contraditória (o planejador precisa decidir);
- falta acesso/credencial/dependência externa;
- o mesmo teste falha após N tentativas de correção (registre o que tentou);
- o passo revelou um trabalho muito maior que o previsto (replaneje a spec);
- o orçamento de iterações/tempo estourou.

Ao escalar, entregue: o objetivo, o que já passou, o ponto exato do bloqueio, as opções e a
recomendação. Nunca fique em silêncio repetindo o mesmo erro.

## Anti-padrões

- Dizer "pronto" sem rodar o teste que prova o critério.
- Commit gigante com várias tasks; ou commit de árvore vermelha.
- Autoaprovação: o mesmo agente implementa e assina o "ok".
- Spec vaga ("melhorar o app") sem critério observável.
- Loop infinito sem limite nem escalonamento.
- Scope creep: aproveitar o passo para "já que estou aqui...".
- Ignorar teste flaky em vez de corrigi-lo/registrá-lo.
- Mudar a spec no meio sem registrar e sem o revisor aprovar.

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
- <gates/testes/evidências por critério>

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
- Bloqueantes: ...
- Melhorias/follow-ups: ...
- Decisão: aprovado / devolver para correção
```

## Checklist rápido do loop

- [ ] Para tarefa grande/complexa: plano detalhado explicado (objetivo, motivação, impacto) e aprovado.
- [ ] Spec escrita e critérios verificáveis.
- [ ] Menor próximo passo escolhido.
- [ ] Implementação + teste do passo.
- [ ] Gates rodados; verde antes do commit.
- [ ] Commit pequeno com referência à spec.
- [ ] `progress.md` atualizado.
- [ ] Revisor comparou com os critérios.
- [ ] Só encerrou com todos os critérios + aprovação.
