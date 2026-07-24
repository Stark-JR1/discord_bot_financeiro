# M020 - Suporte a múltiplas NFs para um único pedido

## Documentos obrigatórios

Antes de iniciar, ler:

- AGENTS.md
- ARQUITETURA.md
- DECISOES.md
- MELHORIAS.md
- PROMPTS_CODEX.md

---

# Objetivo

Adicionar suporte a processos onde um único pedido de compra é atendido por duas ou mais notas fiscais.

Exemplo:

```text
Pedido 20001 = R$ 10.000,00

NF 101 = R$ 4.000,00
NF 102 = R$ 6.000,00

Total NFs = R$ 10.000,00
```

O processo deve ser aprovado se:

```text
soma das NFs = valor do pedido
```

e os demais documentos forem compatíveis.

---

# Regra nova

O sistema deve aceitar:

```text
1 Pedido + N NFs + 1 ou N boletos
```

Nesta tarefa, priorizar:

```text
1 Pedido + N NFs + 1 Boleto
```

---

# Arquivos prováveis

Priorizar:

```text
app/agrupador.py
app/validador.py
app/extrator_campos.py
app/relatorio.py
app/services/processamento_service.py
app/models/
tests/
```

---

# Modelo de dados

Adicionar suporte compatível para:

```python
numeros_nf: list[str]
valor_total_nfs: Decimal | float | None
```

Sem quebrar código antigo.

---

# Agrupamento

O agrupador deve unir NFs ao mesmo pedido quando houver compatibilidade por:

```text
número do pedido
fornecedor
CNPJ
valor
similaridade de nome
```

Se a NF informar pedido no XML/texto, usar essa informação como prioridade.

---

# Validação

Quando houver múltiplas NFs:

```text
valor_total_nfs = soma(valor_nf de cada NF)
```

Validar:

```text
valor_total_nfs == valor_pedido
```

Se houver boleto único:

```text
valor_boleto == valor_total_nfs
```

Se houver divergência:

```text
PENDENTE_VALOR
```

Motivo:

```text
Soma das NFs R$ X diverge do pedido R$ Y.
```

---

# Relatórios

Mostrar:

```text
NFs
Valor Total NFs
Quantidade de NFs
```

Exemplo:

```text
NFs: 101; 102
Valor Total NFs: R$ 10.000,00
Quantidade de NFs: 2
```

---

# Testes obrigatórios

Criar testes para:

```text
pedido com duas NFs cuja soma bate aprova
pedido com duas NFs cuja soma diverge gera PENDENTE_VALOR
pedido com uma NF continua funcionando
boleto único com valor igual à soma das NFs aprova
NFs de fornecedores diferentes não agrupam
```

Executar:

```bash
python -m pytest -q
python -m app.main --dry-run
```

---

# Critério de aceite

```text
[ ] agrupador aceita múltiplas NFs para um pedido
[ ] validador soma valores das NFs
[ ] relatórios exibem NFs múltiplas
[ ] fluxo antigo de uma NF continua funcionando
[ ] testes passam
[ ] nenhuma regra não relacionada foi alterada
```
