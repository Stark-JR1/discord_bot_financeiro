# M021 - Suporte a múltiplos boletos por processo fiscal

## Documentos obrigatórios

Antes de iniciar, ler:

- AGENTS.md
- ARQUITETURA.md
- DECISOES.md
- MELHORIAS.md
- PROMPTS_CODEX.md

---

# Objetivo

Adicionar suporte a processos onde uma NF ou conjunto de NFs possui dois ou mais boletos, geralmente por parcelamento.

Exemplo:

```text
NF 500 = R$ 3.000,00

Boleto 1 = R$ 1.000,00
Boleto 2 = R$ 1.000,00
Boleto 3 = R$ 1.000,00

Total boletos = R$ 3.000,00
```

O processo deve ser aprovado se:

```text
soma dos boletos = valor da NF
```

respeitando a tolerância já existente.

---

# Regra nova

O sistema deve aceitar:

```text
1 ou N Pedidos + 1 ou N NFs + N Boletos
```

Nesta tarefa, focar em:

```text
1 Pedido + 1 NF + N Boletos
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

Adicionar suporte para:

```python
valores_boletos: list[Decimal | float]
valor_total_boletos
quantidade_boletos
```

Sem quebrar compatibilidade.

---

# Agrupamento

O agrupador deve unir múltiplos boletos ao processo quando houver compatibilidade por:

```text
fornecedor
CNPJ
número da NF
número do documento
valor
vencimento/parcela
similaridade de nome
```

---

# Validação

Quando houver múltiplos boletos:

```text
valor_total_boletos = soma(valores_boletos)
```

Validar:

```text
valor_total_boletos == valor_nf
```

Se houver pedido:

```text
valor_total_boletos == valor_nf == valor_pedido
```

Se divergir:

```text
PENDENTE_VALOR
```

Motivo:

```text
Soma dos boletos R$ X diverge da NF R$ Y.
```

---

# Relatórios

Mostrar:

```text
Valor Total Boletos
Quantidade de Boletos
Valores dos Boletos
```

Exemplo:

```text
Quantidade de Boletos: 3
Valores dos Boletos: R$ 1.000,00; R$ 1.000,00; R$ 1.000,00
Valor Total Boletos: R$ 3.000,00
```

---

# Testes obrigatórios

Criar testes para:

```text
NF com três boletos cuja soma bate aprova
NF com boletos cuja soma diverge gera PENDENTE_VALOR
processo com um boleto continua funcionando
boletos de fornecedor diferente não agrupam
boletos duplicados não devem ser somados duas vezes
```

Executar:

```bash
python -m pytest -q
python -m app.main --dry-run
```

---

# Critério de aceite

```text
[ ] agrupador aceita múltiplos boletos
[ ] validador soma boletos corretamente
[ ] boletos duplicados não são somados indevidamente
[ ] relatórios exibem quantidade e soma de boletos
[ ] fluxo antigo de um boleto continua funcionando
[ ] testes passam
[ ] nenhuma regra não relacionada foi alterada
```
