# Ordem de execução - Relacionamentos avançados de processo fiscal

## Objetivo

Executar as melhorias de relacionamento documental em ordem segura.

Essas melhorias aumentam a capacidade do robô de reconhecer processos reais sem bagunçar o motor fiscal, porque aparentemente até nota fiscal resolveu praticar relacionamento poliamoroso com pedido e boleto.

---

# Ordem obrigatória

## 1. M019 - Múltiplos pedidos para uma NF

Executar primeiro.

Motivo:

É o caso real já identificado:

```text
Pedido 16836
Pedido 17337
NF 763
Boleto 763
```

Resultado esperado:

```text
APROVADO
```

---

## 2. M021 - Múltiplos boletos por processo

Executar depois do M019.

Motivo:

Parcelamento é comum e depende de soma de documentos.

---

## 3. M020 - Múltiplas NFs por pedido

Executar por último.

Motivo:

É mais complexo e menos urgente que o caso real já encontrado.

---

# Regra de segurança

Executar apenas uma melhoria por vez.

Após cada melhoria:

```bash
python -m pytest -q
python -m app.main --dry-run
```

Fazer commit separado.

---

# Commits sugeridos

## Para M019

```bash
git commit -m "feat: suporte a multiplos pedidos por processo"
```

## Para M021

```bash
git commit -m "feat: suporte a multiplos boletos por processo"
```

## Para M020

```bash
git commit -m "feat: suporte a multiplas nfs por pedido"
```

---

# Não executar junto
