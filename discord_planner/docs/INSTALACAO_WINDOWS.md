# Instalação no Windows

## 1. Requisitos

- Windows 10 ou 11;
- Python 3.12;
- conta e servidor no Discord;
- bot criado no Discord Developer Portal.

## 2. Preparar o ambiente

Abra o PowerShell dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Criar configuração

```powershell
Copy-Item .env.example .env
notepad .env
```

Preencha pelo menos:

```env
DISCORD_TOKEN=
GUILD_ID=
```

## 4. Inicializar o banco

```powershell
python scripts/init_db.py
```

## 5. Testar

```powershell
pytest
ruff check .
python scripts/healthcheck.py
```

## 6. Executar

```powershell
python run.py
```

Nunca envie o `.env` para o GitHub.
