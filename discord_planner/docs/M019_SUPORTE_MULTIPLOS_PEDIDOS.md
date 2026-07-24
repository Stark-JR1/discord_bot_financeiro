# M019 - Suporte a múltiplos pedidos por processo fiscal

## Documentos obrigatórios

Antes de iniciar, ler:

- AGENTS.md
- ARQUITETURA.md
- DECISOES.md
- MELHORIAS.md
- PROMPTS_CODEX.md

---

# Objetivo

Adicionar suporte a processos fiscais onde uma única NF e um único boleto correspondem a dois ou mais pedidos de compra.

Exemplo real:

```text
Pedido 16836 = R$ 4.482,00
Pedido 17337 = R$ 4.631,00

NF 763 = R$ 9.113,00
Boleto = R$ 9.113,00
```

A NF informa nos dados adicionais:

```text
PEDIDO / FILIAL : 16836 / 4 e PEDIDO / FILIAL : 17337 / 4
```

O sistema deve reconhecer que os dois pedidos pertencem ao mesmo processo.

---

# Regra atual incorreta

Hoje o sistema trata o processo como:

```text
1 Pedido + 1 NF + 1 Boleto
```

Com isso, gera pendências separadas:

```text
Pedido 16836 -> aguardando NF
Pedido 17337 -> aguardando NF
NF 763 + boleto -> aguardando pedido
```

---

# Nova regra

O sistema deve aceitar:

```text
N Pedidos + 1 NF + 1 Boleto
```

Desde que:

```text
soma dos pedidos = valor da NF = valor do boleto
```

---

# Arquivos prováveis

Priorizar:

```text
app/extrator_campos.py
app/agrupador.py
app/validador.py
app/relatorio.py
app/services/processamento_service.py
app/models/
tests/
```

---

# Extração de múltiplos pedidos

Adicionar suporte para:

```python
numeros_pedido: list[str]
```

Sem quebrar compatibilidade.

Se existir apenas um pedido:

```python
numero_pedido = "16836"
numeros_pedido = ["16836"]
```

Se existir mais de um:

```python
numero_pedido = "16836"
numeros_pedido = ["16836", "17337"]
```

---

# Padrões que devem ser capturados

```text
PEDIDO / FILIAL : 16836 / 4 e PEDIDO / FILIAL : 17337 / 4
PEDIDO/FILIAL: 16836/4 E 17337/4
PEDIDO: 16836 e 17337
PEDIDOS: 16836, 17337
PEDIDO / FILIAL : 16836 / 4
```

Remover duplicados e preservar ordem.

---

# Agrupamento

O agrupador deve unir documentos quando:

```text
NF possui pedidos [16836, 17337]
Pedido 16836 existe na entrada
Pedido 17337 existe na entrada
Fornecedor/CNPJ compatível
```

Processo final:

```text
NF 763
Boleto 763
Pedido 16836
Pedido 17337
```

---

# Validação de valores

Quando houver múltiplos pedidos:

```text
valor_total_pedidos = soma(valor de todos os pedidos encontrados)
```

Validar:

```text
valor_total_pedidos == valor_nf
valor_nf == valor_boleto
```

Respeitar a tolerância já existente.

---

# Status esperado

Se tudo bater:

```text
APROVADO
```

Se faltar pedido citado na NF:

```text
PENDENTE_PEDIDO
```

Motivo:

```text
Pedido 17337 citado na NF, mas não encontrado na entrada.
```

Se soma divergir:

```text
PENDENTE_VALOR
```

Motivo:

```text
Soma dos pedidos R$ X diverge da NF R$ Y.
```

---

# Relatórios

Exibir múltiplos pedidos:

```text
16836; 17337
```

Adicionar, se simples:

```text
Valor Total Pedidos
Quantidade de Pedidos
```

---

# Testes obrigatórios

Criar testes para:

```text
NF com dois pedidos no texto
agrupamento com dois pedidos + uma NF + um boleto
soma dos pedidos igual à NF aprova
pedido citado na NF ausente gera pendência
soma dos pedidos divergente gera PENDENTE_VALOR
processo de apenas um pedido continua funcionando
```

Executar:

```bash
python -m pytest -q
python -m app.main --dry-run
```

---

# Caso de teste real

```text
Fornecedor: CHURRASCARIA E LANCHONETE SUL MINAS - ME
CNPJ: 23.527.520/0001-52
NF: 763
Boleto: 9.113,00
Pedido 16836: 4.482,00
Pedido 17337: 4.631,00
Total pedidos: 9.113,00
```

Resultado esperado:

```text
APROVADO
Pedidos: 16836; 17337
Valor total pedidos: R$ 9.113,00
```

---

# Critério de aceite

```text
[ ] extrator captura múltiplos pedidos na NF
[ ] agrupador une N pedidos + NF + boleto
[ ] validador soma valores dos pedidos
[ ] processo real Sul Minas é aprovado
[ ] processos antigos com 1 pedido continuam funcionando
[ ] relatórios exibem múltiplos pedidos
[ ] testes passam
[ ] nenhuma regra fiscal não relacionada foi alterada
```
