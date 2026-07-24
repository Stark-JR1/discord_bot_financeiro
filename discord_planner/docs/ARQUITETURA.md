# Arquitetura

```text
Discord
  ↓
cogs
  ↓
services
  ↓
repositories
  ↓
SQLAlchemy
  ↓
SQLite
```

## Responsabilidades

- `cogs`: interface do Discord;
- `services`: regras de negócio;
- `repositories`: consultas e persistência;
- `models`: tabelas;
- `tasks`: relatórios e cobranças automáticas;
- `views`: confirmações;
- `utils`: moeda, datas, embeds e correlação.

A regra de negócio não depende do Discord, permitindo testes sem conexão externa.
