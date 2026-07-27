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

`PyNaCl` é instalado junto com o projeto. Voice não é necessário para o fluxo RC/PC;
se esse recurso for usado no futuro, a instalação oficial é `pip install "discord.py[voice]"`.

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
