# Configuração Discord

## Message Content Intent

No Discord Developer Portal, abra a aplicação do bot, acesse **Bot** e habilite
**Message Content Intent** em **Privileged Gateway Intents**. Salve a alteração.

No `.env`, mantenha:

```env
ENABLE_MESSAGE_CONTENT=true
```

O valor pode ser `false` quando o ambiente não precisa ler conteúdo de mensagens.
Mesmo habilitado no código, o portal precisa estar configurado para o bot receber
esse conteúdo.

## Voice

O projeto administrativo não usa Voice. `PyNaCl` é incluído para compatibilidade.
O pacote `davey` é opcional na versão atual do discord.py; se Voice for adotado,
instale o extra oficial: `pip install "discord.py[voice]"`.
