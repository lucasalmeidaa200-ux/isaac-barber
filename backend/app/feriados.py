"""Feriados nacionais: busca na BrasilAPI e guarda no banco (cache).

Ordem de consulta para cada ano:
  1) tabela 'feriados' do banco (rápido, sem internet);
  2) BrasilAPI (https://brasilapi.com.br), salvando o resultado na tabela;
  3) se a internet/BrasilAPI falhar, usa uma lista calculada aqui (não é salva,
     assim a BrasilAPI é tentada de novo na próxima consulta).
"""
import json
import urllib.request
from datetime import date, timedelta

URL_BRASILAPI = "https://brasilapi.com.br/api/feriados/v1/{ano}"


def buscar_brasilapi(ano: int) -> list[dict]:
    """Chama a BrasilAPI. Devolve algo como [{'date': '2026-01-01', 'name': '...'}, ...]."""
    pedido = urllib.request.Request(
        URL_BRASILAPI.format(ano=ano), headers={"User-Agent": "isaac-barber/1.0"}
    )
    with urllib.request.urlopen(pedido, timeout=5) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def _pascoa(ano: int) -> date:
    """Calcula a data da Páscoa (algoritmo de Meeus/Jones/Butcher). Base dos feriados móveis."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(ano, mes, dia)


def feriados_reserva(ano: int) -> dict[date, str]:
    """Lista de emergência: feriados nacionais fixos e os móveis ligados à Páscoa."""
    fixos = {
        (1, 1): "Confraternização Universal", (4, 21): "Tiradentes",
        (5, 1): "Dia do Trabalho", (9, 7): "Independência do Brasil",
        (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados",
        (11, 15): "Proclamação da República", (11, 20): "Consciência Negra",
        (12, 25): "Natal",
    }
    lista = {date(ano, m, d): nome for (m, d), nome in fixos.items()}
    pascoa = _pascoa(ano)
    lista[pascoa - timedelta(days=47)] = "Carnaval"
    lista[pascoa - timedelta(days=2)] = "Sexta-feira Santa"
    lista[pascoa + timedelta(days=60)] = "Corpus Christi"
    return lista


def feriados_do_ano(conn, ano: int, buscar=buscar_brasilapi) -> set[date]:
    """Devolve o conjunto de datas que são feriado no ano. 'buscar' pode ser trocado nos testes."""
    linhas = conn.execute(
        "SELECT data FROM feriados WHERE data >= %s AND data <= %s",
        (date(ano, 1, 1), date(ano, 12, 31)),
    ).fetchall()
    if linhas:
        return {linha["data"] for linha in linhas}

    try:
        encontrados = buscar(ano)
        datas = {date.fromisoformat(f["date"]): f["name"] for f in encontrados}
    except Exception:  # sem internet, BrasilAPI fora do ar, resposta estranha...
        return set(feriados_reserva(ano))

    for dia, nome in datas.items():
        conn.execute(
            "INSERT INTO feriados (data, nome) VALUES (%s, %s) ON CONFLICT (data) DO NOTHING",
            (dia, nome[:100]),
        )
    return set(datas)
