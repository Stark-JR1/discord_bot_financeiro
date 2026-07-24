# Comandos do Discord Planner RC/PC

## Operação

### `/processo criar`

Cadastra uma nova medição vinculada a uma RC.

Campos:

- RC;
- fornecedor;
- valor;
- tipo;
- observação opcional.

### `/processo ver`

Consulta por código interno, RC ou PC.

### `/processo listar`

Lista processos e permite filtros por status, fornecedor e tipo.

### `/processo editar`

Altera fornecedor, valor, tipo ou observação enquanto o processo estiver aberto.

### `/processo aprovar-rc`

Move o processo para `Aguardando geração da PC`.

### `/processo registrar-pc`

Registra a PC e move o processo para `PC registrada`.

### `/processo concluir`

Conclui um processo após confirmação.

### `/processo cancelar`

Cancela um processo aberto. Requer perfil Administrador.

### `/processo historico`

Exibe as últimas movimentações.

## Relatórios

### `/relatorio processos`

Gera relatório manual dos processos em aberto.

## Administração

### `/administracao meu-perfil`

Mostra o perfil reconhecido pelo bot.

### `/administracao status`

Mostra se canais e cargos foram configurados.
