"""Lógica de agendamento: horários livres, agendar, listar e cancelar.

As funções recebem a conexão com o banco ('conn') e levantam ErroNegocio quando
algo viola uma regra. As rotas (rotas/agendamentos.py) só traduzem isso para HTTP.
"""
from datetime import date, datetime

from app import regras
from app.feriados import feriados_do_ano


class ErroNegocio(Exception):
    """Erro previsto (ex.: horário ocupado). Carrega o código HTTP e a mensagem para o cliente."""

    def __init__(self, status: int, mensagem: str):
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem


# Códigos de erro do PostgreSQL que as regras do banco (schema.sql) podem disparar
UNICA_VIOLADA = "23505"      # agend_um_por_dia (1 agendamento por dia por cliente)
SOBREPOSTO = "23P01"         # agend_sem_sobreposicao (horário já ocupado)
REGRA_VIOLADA = "23514"      # agend_horario_valido (fora do horário de funcionamento)


# --------------------------------------------------------------------------
# Consultas auxiliares
# --------------------------------------------------------------------------
def _dia_fechado(conn, dia: date, feriados: set[date]) -> str | None:
    """Motivo pelo qual o dia está fechado (domingo, segunda, feriado, aviso do barbeiro)."""
    fechados = {
        linha["data"]
        for linha in conn.execute("SELECT data FROM dias_fechados WHERE data = %s", (dia,)).fetchall()
    }
    return regras.motivo_fechado(dia, feriados, fechados)


def _ocupadas(conn, dia: date) -> set[int]:
    """Horas já ocupadas por agendamentos ativos no dia."""
    linhas = conn.execute(
        "SELECT hora_inicio, pessoas FROM agendamentos WHERE data = %s AND status = 'ativo'",
        (dia,),
    ).fetchall()
    return regras.horas_ocupadas(linhas)


def _checar_pessoas(pessoas: int) -> None:
    if pessoas not in (1, 2):
        raise ErroNegocio(400, "A quantidade de pessoas deve ser 1 ou 2.")


# --------------------------------------------------------------------------
# Serviços e horários
# --------------------------------------------------------------------------
def listar_servicos(conn) -> list[dict]:
    return conn.execute(
        "SELECT id, nome, preco FROM servicos WHERE ativo ORDER BY id"
    ).fetchall()


def horarios_do_dia(conn, usuario_id: int, dia: date, pessoas: int, momento: datetime) -> dict:
    """Grade de horários de um dia (usada na Tela 2 do app)."""
    _checar_pessoas(pessoas)
    erro = regras.validar_janela(dia, momento.date())
    if erro:
        raise ErroNegocio(400, erro)

    ja_tem = conn.execute(
        "SELECT 1 FROM agendamentos WHERE usuario_id = %s AND data = %s AND status = 'ativo'",
        (usuario_id, dia),
    ).fetchone() is not None

    motivo = _dia_fechado(conn, dia, feriados_do_ano(conn, dia.year))
    if motivo:
        return {"data": dia, "aberto": False, "motivo": motivo, "ja_tem_agendamento": ja_tem, "horarios": []}

    horarios = regras.listar_horarios(dia, pessoas, _ocupadas(conn, dia), momento)
    return {"data": dia, "aberto": True, "motivo": None, "ja_tem_agendamento": ja_tem, "horarios": horarios}


# --------------------------------------------------------------------------
# Agendar
# --------------------------------------------------------------------------
def criar_agendamento(
    conn, usuario_id: int, servico_id: int, dia: date, hora: int, pessoas: int, momento: datetime
) -> dict:
    _checar_pessoas(pessoas)
    erro = regras.validar_janela(dia, momento.date())
    if erro:
        raise ErroNegocio(400, erro)

    servico = conn.execute(
        "SELECT id, nome, preco FROM servicos WHERE id = %s AND ativo", (servico_id,)
    ).fetchone()
    if not servico:
        raise ErroNegocio(400, "Serviço inválido.")

    motivo = _dia_fechado(conn, dia, feriados_do_ano(conn, dia.year))
    if motivo:
        raise ErroNegocio(400, motivo)

    motivo = regras.motivo_indisponivel(hora, pessoas, dia, _ocupadas(conn, dia), momento)
    if motivo:
        raise ErroNegocio(409, motivo)

    valor_total = servico["preco"] * pessoas  # preço do serviço x número de pessoas

    # O banco é a última barreira: se dois clientes tentarem o mesmo horário ao mesmo
    # tempo, só um consegue e o outro recebe um erro que traduzimos aqui.
    try:
        agendamento = conn.execute(
            """
            INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, data, hora_inicio, pessoas, valor_total, status
            """,
            (usuario_id, servico_id, dia, hora, pessoas, valor_total),
        ).fetchone()
    except Exception as erro:
        codigo = getattr(erro, "sqlstate", None)
        if codigo == UNICA_VIOLADA:
            raise ErroNegocio(409, "Você já tem um agendamento neste dia. Escolha outra data.")
        if codigo == SOBREPOSTO:
            raise ErroNegocio(409, "Esse horário não está mais disponível.")
        if codigo == REGRA_VIOLADA:
            raise ErroNegocio(400, "Horário fora do funcionamento da barbearia.")
        raise

    conn.execute(
        "INSERT INTO notificacoes (usuario_id, mensagem) VALUES (%s, %s)",
        (usuario_id, f"Agendamento confirmado: {dia:%d/%m/%Y} às {hora}h ({servico['nome']})."),
    )
    agendamento["servico"] = servico["nome"]
    return agendamento


# --------------------------------------------------------------------------
# Listar, detalhar e cancelar
# --------------------------------------------------------------------------
_CAMPOS = """a.id, a.data, a.hora_inicio, a.pessoas, a.valor_total, a.status,
             s.nome AS servico"""


def meus_agendamentos(conn, usuario_id: int, hoje: date) -> list[dict]:
    """Agendamentos ativos do cliente de hoje em diante."""
    return conn.execute(
        f"""
        SELECT {_CAMPOS}
        FROM agendamentos a JOIN servicos s ON s.id = a.servico_id
        WHERE a.usuario_id = %s AND a.status = 'ativo' AND a.data >= %s
        ORDER BY a.data, a.hora_inicio
        """,
        (usuario_id, hoje),
    ).fetchall()


def obter_agendamento(conn, usuario_id: int, agendamento_id: int) -> dict:
    """Detalhes de um agendamento. Só o dono consegue ver (senão responde 'não encontrado')."""
    agendamento = conn.execute(
        f"""
        SELECT {_CAMPOS}
        FROM agendamentos a JOIN servicos s ON s.id = a.servico_id
        WHERE a.id = %s AND a.usuario_id = %s
        """,
        (agendamento_id, usuario_id),
    ).fetchone()
    if not agendamento:
        raise ErroNegocio(404, "Agendamento não encontrado.")
    return agendamento


def cancelar_agendamento(conn, usuario_id: int, agendamento_id: int, momento: datetime) -> dict:
    """Cancela o agendamento: o horário volta a ficar livre e o cliente recebe uma notificação."""
    atual = obter_agendamento(conn, usuario_id, agendamento_id)
    if atual["status"] != "ativo":
        raise ErroNegocio(409, "Este agendamento já foi cancelado.")
    if atual["data"] < momento.date() or (
        atual["data"] == momento.date() and atual["hora_inicio"] <= momento.hour
    ):
        raise ErroNegocio(400, "Não é possível cancelar um agendamento que já começou ou passou.")

    conn.execute(
        """
        UPDATE agendamentos SET status = 'cancelado', cancelado_em = now()
        WHERE id = %s AND usuario_id = %s AND status = 'ativo'
        """,
        (agendamento_id, usuario_id),
    )
    conn.execute(
        "INSERT INTO notificacoes (usuario_id, mensagem) VALUES (%s, %s)",
        (usuario_id, f"Agendamento cancelado: {atual['data']:%d/%m/%Y} às {atual['hora_inicio']}h."),
    )
    return {"mensagem": "Agendamento cancelado com sucesso."}
