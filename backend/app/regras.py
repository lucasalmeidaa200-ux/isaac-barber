"""Regras de negócio do Isaac Barber (horários de funcionamento e disponibilidade).

Este arquivo NÃO acessa banco nem internet: recebe os dados prontos e devolve o resultado.
Por isso é fácil de testar (veja tests/test_regras.py).
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# Fuso horário da barbearia (evita erro se o servidor estiver em outro país)
FUSO = ZoneInfo("America/Sao_Paulo")

# Horas em que um atendimento PODE COMEÇAR (cada atendimento dura 1 hora)
HORAS_TER_A_SEX = [10, 11, 13, 14, 15, 16, 17, 18]  # almoço das 12h às 13h; fecha às 19h
HORAS_SABADO = [10, 11, 12, 13, 14]  # 10h às 15h, sem almoço

HORA_ALMOCO = 12
DIAS_MAXIMOS_ANTECEDENCIA = 60  # o cliente só agenda até 60 dias à frente


def agora() -> datetime:
    """Data e hora de agora no fuso de São Paulo."""
    return datetime.now(FUSO)


def horas_de_funcionamento(dia: date) -> list[int] | None:
    """Horas em que se pode começar um atendimento. None = fechado (segunda e domingo)."""
    dia_semana = dia.weekday()  # segunda = 0 ... domingo = 6
    if 1 <= dia_semana <= 4:  # terça a sexta
        return HORAS_TER_A_SEX
    if dia_semana == 5:  # sábado
        return HORAS_SABADO
    return None


def motivo_fechado(dia: date, feriados: set[date], dias_fechados: set[date]) -> str | None:
    """Explica por que a barbearia não abre no dia. None = aberto."""
    if horas_de_funcionamento(dia) is None:
        return "Fechado às segundas e domingos."
    if dia in feriados:
        return "Fechado por causa de feriado."
    if dia in dias_fechados:
        return "Fechado neste dia por aviso do barbeiro."
    return None


def validar_janela(dia: date, hoje: date) -> str | None:
    """Confere se a data está dentro do prazo permitido. Devolve a mensagem de erro ou None."""
    if dia < hoje:
        return "Não é possível agendar em uma data que já passou."
    if dia > hoje + timedelta(days=DIAS_MAXIMOS_ANTECEDENCIA):
        return f"Só é possível agendar com até {DIAS_MAXIMOS_ANTECEDENCIA} dias de antecedência."
    return None


def horas_ocupadas(agendamentos: list[dict]) -> set[int]:
    """Transforma agendamentos em um conjunto de horas ocupadas.

    Cada agendamento ocupa 'pessoas' horas seguidas: 2 pessoas às 14h ocupam 14h e 15h.
    """
    ocupadas: set[int] = set()
    for a in agendamentos:
        for k in range(a["pessoas"]):
            ocupadas.add(a["hora_inicio"] + k)
    return ocupadas


def motivo_indisponivel(
    hora: int, pessoas: int, dia: date, ocupadas: set[int], momento: datetime
) -> str | None:
    """Diz por que o horário NÃO pode ser agendado. None = pode agendar."""
    funcionamento = horas_de_funcionamento(dia)
    if funcionamento is None:
        return "Fechado neste dia."
    if dia.weekday() != 5 and hora == HORA_ALMOCO:
        return "Horário de almoço."
    if hora not in funcionamento:
        return "Fora do horário de funcionamento."

    # Com 2 pessoas, a hora seguinte também precisa existir (não invade o almoço
    # nem passa do fechamento) e estar livre.
    for k in range(pessoas):
        if hora + k not in funcionamento:
            return "Com 2 pessoas é preciso ter 2 horários seguidos."
        if hora + k in ocupadas:
            return "Horário ocupado."

    # Hoje: não deixa agendar horas que já começaram
    if dia == momento.date() and hora <= momento.hour:
        return "Horário já passou."
    return None


def listar_horarios(
    dia: date, pessoas: int, ocupadas: set[int], momento: datetime
) -> list[dict]:
    """Lista todos os horários do dia dizendo quais estão livres (para montar a grade do app)."""
    horas = list(horas_de_funcionamento(dia) or [])
    if dia.weekday() != 5 and horas:  # terça a sexta: mostra o almoço como bloqueado
        horas = sorted(horas + [HORA_ALMOCO])
    resultado = []
    for h in horas:
        motivo = motivo_indisponivel(h, pessoas, dia, ocupadas, momento)
        resultado.append({"hora": h, "livre": motivo is None, "motivo": motivo})
    return resultado
