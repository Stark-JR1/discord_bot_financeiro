# Discord Planner RC/PC

Bot Discord para controlar medições e acompanhar o fluxo:

```text
RC cadastrada
→ Aguardando aprovação
→ RC aprovada
→ Aguardando PC
→ PC registrada
→ Processo concluído
```

O projeto não possui integração com Rodopar. Os registros e atualizações são realizados manualmente pelo Discord.

## Principais recursos

- cadastro de RC, fornecedor, valor e tipo;
- datas automáticas;
- histórico completo;
- aprovação da RC;
- registro da PC;
- conclusão e cancelamento;
- relatório manual e diário;
- cobranças automáticas de processos parados;
- níveis de alerta e crítico;
- controle por cargos;
- logs rotativos;
- backup do SQLite;
- healthcheck;
- suporte a Windows e Docker.

## Instalação rápida no Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python scripts/init_db.py
pytest
python scripts/healthcheck.py
python run.py
```

O pacote inclui `PyNaCl` para eliminar o aviso de suporte a voz. Voz não é usada
pelos comandos administrativos. Em versões recentes do discord.py, `davey` é um
extra opcional de Voice; para recursos de voz completos, use `pip install "discord.py[voice]"`.

Defina `ENABLE_MESSAGE_CONTENT=true` no `.env` quando o bot precisar ler conteúdo,
anexos ou componentes de mensagens. Habilite também **Message Content Intent** no
Discord Developer Portal, em *Application → Bot → Privileged Gateway Intents*.

## Comandos

```text
/ping

/processo criar
/processo ver
/processo listar
/processo editar
/processo historico
/processo aprovar-rc
/processo registrar-pc
/processo concluir
/processo cancelar

/relatorio processos

/administracao meu-perfil
/administracao status
```

## Produção com Docker

```bash
docker compose up -d --build
```

## Documentação

```text
docs/COMANDOS.md
docs/INSTALACAO_WINDOWS.md
docs/CONFIGURACAO.md
docs/ARQUITETURA.md
docs/BACKUP_RESTAURACAO.md
docs/PRODUCAO.md
```

## Segurança

- nunca publique o `.env`;
- nunca grave o token no código;
- configure cargos antes de liberar o servidor;
- faça backup antes de atualizar;
- preserve `data/`, `logs/` e `backups/`.
