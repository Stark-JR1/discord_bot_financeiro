# Execução contínua

## Opção 1: Windows

Use:

```text
scripts/start_bot.bat
```

No Agendador de Tarefas:

- iniciar ao ligar o computador;
- executar mesmo sem usuário conectado;
- reiniciar em caso de falha;
- apontar para o arquivo `.bat`.

## Opção 2: Docker

```bash
docker compose up -d --build
docker compose logs -f
```

## Verificações

```bash
python scripts/healthcheck.py
python scripts/backup.py
```

## Persistência

As pastas abaixo devem ser preservadas:

```text
data/
logs/
backups/
```

## Atualização

1. faça backup;
2. pare o bot;
3. atualize os arquivos;
4. execute testes e healthcheck;
5. inicie novamente.
