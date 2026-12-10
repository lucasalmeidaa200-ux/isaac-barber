"""Rotas de agendamento. Todas exigem login (token JWT no cabeçalho Authorization)."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from app import agenda, regras
from app.banco import obter_conexao
from app.schemas import AgendamentoEntrada
from app.seguranca import usuario_atual

router = APIRouter(tags=["Agendamentos"])


def _traduzir(funcao, *args):
    """Executa a lógica e transforma ErroNegocio em erro HTTP (o que desfaz a transação)."""
    try:
        return funcao(*args)
    except agenda.ErroNegocio as erro:
        raise HTTPException(erro.status, erro.mensagem)


@router.get("/servicos")
def servicos(usuario=Depends(usuario_atual), conn=Depends(obter_conexao)):
    """Lista os serviços e preços (corte simples, barba, plano mensal...)."""
    return agenda.listar_servicos(conn)


@router.get("/horarios")
def horarios(
    data: date = Query(description="Dia desejado, no formato AAAA-MM-DD"),
    pessoas: int = Query(1, description="1 ou 2 pessoas"),
    usuario=Depends(usuario_atual),
    conn=Depends(obter_conexao),
):
    """Grade de horários do dia, informando quais estão livres (Tela 2 do app)."""
    return _traduzir(agenda.horarios_do_dia, conn, usuario["id"], data, pessoas, regras.agora())


@router.post("/agendamentos", status_code=201)
def agendar(
    dados: AgendamentoEntrada,
    usuario=Depends(usuario_atual),
    conn=Depends(obter_conexao),
):
    """Cria um agendamento para o cliente logado."""
    return _traduzir(
        agenda.criar_agendamento, conn, usuario["id"],
        dados.servico_id, dados.data, dados.hora, dados.pessoas, regras.agora(),
    )


@router.get("/agendamentos/meus")
def meus(usuario=Depends(usuario_atual), conn=Depends(obter_conexao)):
    """Agendamentos ativos do cliente (aba 'Meu agendamento')."""
    return agenda.meus_agendamentos(conn, usuario["id"], regras.agora().date())


@router.get("/agendamentos/{agendamento_id}")
def detalhe(agendamento_id: int, usuario=Depends(usuario_atual), conn=Depends(obter_conexao)):
    """Detalhes de um agendamento (Tela 3)."""
    return _traduzir(agenda.obter_agendamento, conn, usuario["id"], agendamento_id)


@router.delete("/agendamentos/{agendamento_id}")
def cancelar(agendamento_id: int, usuario=Depends(usuario_atual), conn=Depends(obter_conexao)):
    """Cancela o agendamento e libera o horário."""
    return _traduzir(agenda.cancelar_agendamento, conn, usuario["id"], agendamento_id, regras.agora())
