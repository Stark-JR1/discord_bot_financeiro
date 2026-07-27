from __future__ import annotations

from collections.abc import Sequence

from bot.models.historico import HistoricoProcesso
from bot.models.processo import Processo
from bot.services.relatorio_service import RelatorioService
from bot.utils.datas import formatar_data_hora
from bot.utils.moeda import formatar_brl
from bot.utils.presentation import status_com_emoji


def criar_embed_processo(processo: Processo):
    import discord

    cor = {
        "AGUARDANDO_APROVACAO_RC": discord.Color.red(),
        "AGUARDANDO_GERACAO_PC": discord.Color.gold(),
        "PC_REGISTRADA": discord.Color.orange(),
        "CONCLUIDO": discord.Color.green(),
        "CANCELADO": discord.Color.dark_grey(),
    }[processo.status.value]

    embed = discord.Embed(
        title=f"📄 {processo.codigo_processo}",
        description=status_com_emoji(processo.status),
        color=cor,
    )
    embed.add_field(name="RC", value=f"`{processo.numero_rc}`", inline=True)
    embed.add_field(
        name="PC",
        value=f"`{processo.numero_pc}`" if processo.numero_pc else "Não registrada",
        inline=True,
    )
    embed.add_field(name="Tipo", value=processo.tipo_servico.descricao, inline=True)
    embed.add_field(name="Fornecedor", value=processo.fornecedor, inline=False)
    embed.add_field(name="Valor", value=formatar_brl(processo.valor), inline=True)
    embed.add_field(
        name="Cadastro",
        value=formatar_data_hora(processo.data_cadastro),
        inline=True,
    )
    embed.add_field(
        name="Responsável",
        value=processo.criado_por_nome,
        inline=True,
    )
    embed.add_field(
        name="Dias parado",
        value=str(RelatorioService.dias_parado(processo)),
        inline=True,
    )
    if processo.observacao:
        embed.add_field(
            name="Observação",
            value=processo.observacao[:1024],
            inline=False,
        )
    if processo.motivo_cancelamento:
        embed.add_field(
            name="Motivo do cancelamento",
            value=processo.motivo_cancelamento[:1024],
            inline=False,
        )
    embed.set_footer(text=f"Última atualização: {formatar_data_hora(processo.updated_at)}")
    return embed


# Compatibilidade com os comandos existentes; todos usam o mesmo layout centralizado.
processo_para_embed = criar_embed_processo


def historico_para_embed(
    processo: Processo,
    historicos: Sequence[HistoricoProcesso],
):
    import discord

    embed = discord.Embed(
        title=f"🕘 Histórico — {processo.codigo_processo}",
        description=status_com_emoji(processo.status),
        color=discord.Color.blurple(),
    )
    if not historicos:
        embed.add_field(
            name="Movimentações",
            value="Nenhuma movimentação registrada.",
            inline=False,
        )
        return embed

    linhas: list[str] = []
    for item in historicos[-15:]:
        linhas.append(
            f"**{formatar_data_hora(item.data_hora)}** — {item.descricao}\n👤 {item.usuario_nome}"
        )
    embed.add_field(
        name="Últimas movimentações",
        value="\n\n".join(linhas)[:1024],
        inline=False,
    )
    if len(historicos) > 15:
        embed.set_footer(text=f"Mostrando 15 de {len(historicos)} movimentações.")
    return embed
