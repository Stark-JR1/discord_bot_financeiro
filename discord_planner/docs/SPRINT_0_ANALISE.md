# SPRINT 0 — ANÁLISE E PREPARAÇÃO

## Projeto

Bot Discord para controle operacional de processos de RC e PC.

## Status

Sprint 0 concluída.

Nenhum código do bot foi criado nesta etapa.

---

# 1. Plano confirmado

A ordem das sprints foi validada e será mantida:

```text
Sprint 0  — Análise e preparação
Sprint 1  — Estrutura base
Sprint 2  — Modelos e banco de dados
Sprint 3  — Repositórios
Sprint 4  — Serviço de processos
Sprint 5  — Cadastro e consulta no Discord
Sprint 6  — Atualização do fluxo RC e PC
Sprint 7  — Relatório manual
Sprint 8  — Relatório diário automático
Sprint 9  — Cobranças automáticas
Sprint 10 — Permissões
Sprint 11 — Logs e tratamento de erros
Sprint 12 — Testes finais e documentação
Sprint 13 — Polimento visual
Sprint 14 — Preparação para produção
```

A sequência está correta porque separa:

- infraestrutura;
- persistência;
- regras de negócio;
- interface Discord;
- automações;
- governança;
- acabamento e produção.

As regras de negócio serão mantidas fora dos comandos do Discord, evitando que o bot vire um conjunto de comandos acoplados e difíceis de testar.

---

# 2. Decisões técnicas confirmadas

## Linguagem

```text
Python 3.12+
```

Motivo:

- compatível com o ambiente atual do usuário;
- adequado para automação corporativa;
- boa integração com Discord;
- simples de manter;
- compatível com SQLite e PostgreSQL.

## Biblioteca Discord

```text
discord.py
```

## Banco inicial

```text
SQLite
```

O banco será configurado por URL para permitir migração futura para PostgreSQL sem reescrever toda a aplicação.

## ORM

```text
SQLAlchemy 2.x
```

Será utilizada a API moderna do SQLAlchemy.

## Configuração

```text
python-dotenv
```

Credenciais e IDs ficarão no `.env`.

## Testes

```text
pytest
pytest-asyncio
```

## Qualidade

```text
ruff
mypy
```

O uso do Black não será obrigatório inicialmente porque o Ruff já pode assumir a formatação, reduzindo ferramentas duplicadas.

## Agendamento

Na primeira versão:

```text
discord.ext.tasks
```

Motivo:

- menor quantidade de dependências;
- integração direta com o ciclo de vida do bot;
- suficiente para relatório diário e cobranças.

APScheduler só será considerado se surgirem regras de agenda mais complexas.

---

# 3. Perfil operacional considerado

O projeto será criado para:

- execução principal em Windows;
- desenvolvimento pelo VS Code;
- comandos simples;
- mensagens claras em português;
- baixo custo de manutenção;
- uso individual inicial;
- possibilidade de inclusão futura de gerente e Suprimentos;
- rastreabilidade completa;
- evolução incremental;
- nenhuma integração com Rodopar.

A interface não deverá exigir conhecimento técnico do usuário para registrar ou acompanhar processos.

Exemplo de operação esperada:

```text
RC 14000
Hotel Caminho do Mar
R$ 10.000,00
```

O sistema deverá representar isso de forma estruturada, mantendo:

- RC;
- fornecedor;
- valor;
- data automática;
- status;
- responsável;
- histórico.

---

# 4. Fluxo de negócio validado

Fluxo principal:

```text
AGUARDANDO_APROVACAO_RC
→ AGUARDANDO_GERACAO_PC
→ PC_REGISTRADA
→ CONCLUIDO
```

Fluxo de cancelamento:

```text
QUALQUER_STATUS_ABERTO
→ CANCELADO
```

Não será permitido:

- registrar PC antes da aprovação da RC;
- concluir sem número de PC;
- aprovar RC duas vezes;
- reutilizar RC;
- reutilizar PC;
- alterar processo concluído ou cancelado sem ação administrativa futura;
- apagar processo fisicamente.

---

# 5. Ajustes recomendados ao escopo

## 5.1 Código da RC

O número da RC não deve ser limitado apenas a inteiro.

Será salvo como texto:

```text
String
```

Isso evita problemas caso futuramente existam:

```text
14000-A
RC-14000
0014000
```

## 5.2 Código da PC

O mesmo tratamento será aplicado à PC.

## 5.3 Valor monetário

Valores não serão armazenados como `float`.

Será usado:

```text
Decimal
```

Isso evita erros de arredondamento.

## 5.4 Datas

Internamente, as datas serão armazenadas com timezone.

Apresentação:

```text
America/Sao_Paulo
```

## 5.5 Código interno do processo

Formato:

```text
PROC-AAAA-NNNN
```

Exemplo:

```text
PROC-2026-0001
```

A sequência será anual e gerada dentro de transação para reduzir risco de duplicidade.

## 5.6 Exclusão

Não haverá exclusão física no MVP.

Será utilizado:

- cancelamento;
- inativação administrativa futura;
- histórico.

## 5.7 Migrações

O MVP poderá iniciar com criação automática das tabelas.

Antes de produção contínua ou migração para PostgreSQL, deverá ser adicionada uma sprint específica para:

```text
Alembic
```

## 5.8 Relatório diário

O relatório diário deverá listar processos abertos, mas evitar mensagens excessivamente grandes.

Estratégia:

- resumo geral;
- processos críticos primeiro;
- divisão automática em várias mensagens;
- limite de itens configurável futuramente.

---

# 6. Riscos técnicos identificados

## 6.1 Sincronização dos slash commands

Durante o desenvolvimento, comandos globais do Discord podem demorar para aparecer.

Mitigação:

- utilizar `GUILD_ID` em desenvolvimento;
- sincronizar comandos diretamente no servidor de teste;
- usar comandos globais somente em produção.

## 6.2 Intents e permissões do bot

O bot poderá conectar, mas não responder corretamente se:

- não estiver no servidor;
- não tiver permissão para enviar mensagens;
- não tiver permissão para usar comandos;
- o canal configurado não existir.

Mitigação:

- validação na inicialização;
- logs claros;
- README com checklist.

## 6.3 SQLite e concorrência

SQLite é adequado ao MVP e ao uso inicial, mas tem limitação com muitas escritas simultâneas.

Mitigação:

- transações curtas;
- sessões bem controladas;
- índices;
- migração futura para PostgreSQL caso o uso cresça.

## 6.4 Alertas duplicados

O reinício do bot ou falha de rede poderá causar repetição de alertas.

Mitigação:

- registrar último alerta;
- verificar data antes do envio;
- tornar a rotina idempotente.

## 6.5 Alterações fora de sequência

Botões antigos ou comandos repetidos podem tentar alterar um processo que já mudou.

Mitigação:

- validar o status no serviço no momento da ação;
- nunca confiar apenas no estado exibido no embed.

## 6.6 Formatação de moeda

Usuários podem informar:

```text
10000
10.000
10.000,00
R$ 10.000,00
```

Mitigação:

- criar função central de normalização;
- validar antes de salvar;
- apresentar sempre no padrão brasileiro.

## 6.7 Processo parado

“Tempo parado” precisa considerar a última alteração relevante, não somente a data de cadastro.

Mitigação:

- utilizar `updated_at`;
- registrar transições;
- separar futuramente atualização operacional de alteração meramente administrativa, caso necessário.

---

# 7. Dependências iniciais aprovadas

Dependências de execução previstas:

```text
discord.py
SQLAlchemy
python-dotenv
```

Dependências de desenvolvimento previstas:

```text
pytest
pytest-asyncio
ruff
mypy
```

Não serão incluídas nesta fase:

```text
FastAPI
Flask
PostgreSQL driver
Redis
Ollama
LLM
APScheduler
Docker SDK
```

Dependência que não tem uso real não será instalada apenas para ornamentar o `requirements.txt`, um hábito humano estranhamente popular.

---

# 8. Arquitetura aprovada

Estrutura modular simples:

```text
bot/
├── cogs/
├── models/
├── repositories/
├── services/
├── tasks/
├── utils/
└── views/
```

Responsabilidades:

```text
cogs          → entrada e saída do Discord
models        → estrutura do banco
repositories  → acesso aos dados
services      → regras de negócio
tasks         → rotinas automáticas
utils         → funções auxiliares
views         → botões, modais e confirmações
```

A arquitetura é suficiente para o projeto sem aplicar Clean Architecture completa antes de o comando `/ping` sequer existir.

---

# 9. Estratégia de validação

Cada sprint deverá terminar com:

```text
arquivos criados
arquivos alterados
testes executados
resultado dos testes
pendências
limites da sprint
```

Antes de avançar:

```text
1. executar testes;
2. verificar lint;
3. verificar importações;
4. conferir escopo;
5. gerar pacote atualizado.
```

---

# 10. Pendências para etapas futuras

Não são bloqueios da Sprint 1:

- token do bot;
- ID do servidor;
- IDs dos canais;
- IDs dos cargos;
- horário definitivo do relatório;
- local definitivo onde o bot ficará ligado;
- definição de backup em produção.

Esses dados serão configuráveis e não ficarão gravados no código.

---

# 11. Resultado da Sprint 0

```text
Plano: APROVADO
Ordem das sprints: APROVADA
Stack: APROVADA
Fluxo RC/PC: APROVADO
Riscos: IDENTIFICADOS
Dependências: DEFINIDAS
Código criado: NÃO
Próxima etapa: SPRINT 1 — ESTRUTURA BASE
```
