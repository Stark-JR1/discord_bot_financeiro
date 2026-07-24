# Backup e restauração

## Criar backup

Com o ambiente virtual ativado:

```powershell
python scripts/backup.py
```

O arquivo será criado em:

```text
backups/
```

## Restaurar

1. encerre o bot;
2. preserve uma cópia do banco atual;
3. copie o arquivo de backup para `data/planner.db`;
4. execute o healthcheck;
5. inicie novamente.

Nunca restaure o banco enquanto o bot estiver gravando dados.
