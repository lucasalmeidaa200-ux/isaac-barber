"""Testes das regras de horário e feriados.

Para rodar (na pasta backend, sem precisar de banco nem internet):
    python -m unittest tests.test_regras -v
"""
import unittest
from datetime import date, datetime

from app import regras
from app.feriados import feriados_do_ano, feriados_reserva

# Datas de 2026 usadas nos testes
TER, SAB, DOM, SEG, SEX_NATAL = date(2026, 12, 15), date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 25)


def momento(dia=date(2026, 12, 9), hora=15):
    """Um 'agora' fixo, para os testes não dependerem do relógio."""
    return datetime(dia.year, dia.month, dia.day, hora, 0, tzinfo=regras.FUSO)


class TestFuncionamento(unittest.TestCase):
    def test_dias_de_semana(self):
        self.assertEqual(regras.horas_de_funcionamento(TER), [10, 11, 13, 14, 15, 16, 17, 18])
        self.assertEqual(regras.horas_de_funcionamento(SAB), [10, 11, 12, 13, 14])
        self.assertIsNone(regras.horas_de_funcionamento(DOM))
        self.assertIsNone(regras.horas_de_funcionamento(SEG))

    def test_motivos_de_fechamento(self):
        self.assertIsNone(regras.motivo_fechado(TER, set(), set()))
        self.assertIn("segundas e domingos", regras.motivo_fechado(SEG, set(), set()))
        self.assertIn("segundas e domingos", regras.motivo_fechado(DOM, set(), set()))
        self.assertIn("feriado", regras.motivo_fechado(SEX_NATAL, {SEX_NATAL}, set()))
        self.assertIn("barbeiro", regras.motivo_fechado(TER, set(), {TER}))


class TestJanela(unittest.TestCase):
    def test_limites(self):
        hoje = date(2026, 12, 9)
        self.assertIsNone(regras.validar_janela(hoje, hoje))
        self.assertIsNone(regras.validar_janela(date(2027, 2, 7), hoje))   # exatamente 60 dias
        self.assertIsNotNone(regras.validar_janela(date(2027, 2, 8), hoje))  # 61 dias
        self.assertIsNotNone(regras.validar_janela(date(2026, 12, 8), hoje))  # ontem


class TestDisponibilidade(unittest.TestCase):
    def livre(self, dia, hora, pessoas=1, ocupadas=frozenset(), agora_=None):
        return regras.motivo_indisponivel(hora, pessoas, dia, set(ocupadas), agora_ or momento()) is None

    def test_um_agendamento_comum(self):
        self.assertTrue(self.livre(TER, 14))

    def test_almoco_so_de_terca_a_sexta(self):
        self.assertFalse(self.livre(TER, 12))
        self.assertTrue(self.livre(SAB, 12))   # sábado não tem almoço

    def test_duas_pessoas_ocupam_duas_horas_seguidas(self):
        self.assertEqual(regras.horas_ocupadas([{"hora_inicio": 14, "pessoas": 2}]), {14, 15})
        self.assertTrue(self.livre(TER, 14, 2))
        self.assertFalse(self.livre(TER, 14, 2, ocupadas={15}))   # a hora seguinte está ocupada
        self.assertFalse(self.livre(TER, 13, 2, ocupadas={14}))

    def test_duas_pessoas_as_11h_invadem_o_almoco(self):
        self.assertFalse(self.livre(TER, 11, 2))
        self.assertTrue(self.livre(TER, 11, 1))

    def test_ultima_hora_so_aceita_uma_pessoa(self):
        self.assertFalse(self.livre(TER, 18, 2))
        self.assertTrue(self.livre(TER, 18, 1))
        self.assertFalse(self.livre(SAB, 14, 2))
        self.assertTrue(self.livre(SAB, 14, 1))
        self.assertTrue(self.livre(SAB, 13, 2))

    def test_fora_do_horario(self):
        self.assertFalse(self.livre(TER, 9))
        self.assertFalse(self.livre(TER, 19))
        self.assertFalse(self.livre(SAB, 15))
        self.assertFalse(self.livre(DOM, 10))

    def test_horario_ocupado(self):
        self.assertFalse(self.livre(TER, 14, ocupadas={14}))

    def test_hoje_nao_deixa_agendar_hora_que_ja_comecou(self):
        hoje = date(2026, 12, 9)  # quarta-feira
        agora_ = momento(hoje, 15)
        self.assertFalse(self.livre(hoje, 14, agora_=agora_))
        self.assertFalse(self.livre(hoje, 15, agora_=agora_))
        self.assertTrue(self.livre(hoje, 16, agora_=agora_))


class TestGrade(unittest.TestCase):
    def test_terca_mostra_almoco_bloqueado(self):
        grade = {h["hora"]: h for h in regras.listar_horarios(TER, 1, set(), momento())}
        self.assertEqual(sorted(grade), [10, 11, 12, 13, 14, 15, 16, 17, 18])
        self.assertFalse(grade[12]["livre"])
        self.assertEqual(sum(h["livre"] for h in grade.values()), 8)

    def test_sabado_sem_almoco(self):
        grade = regras.listar_horarios(SAB, 1, set(), momento())
        self.assertEqual([h["hora"] for h in grade], [10, 11, 12, 13, 14])
        self.assertTrue(all(h["livre"] for h in grade))

    def test_grade_para_duas_pessoas(self):
        grade = {h["hora"]: h["livre"] for h in regras.listar_horarios(TER, 2, set(), momento())}
        self.assertFalse(grade[11])
        self.assertFalse(grade[18])
        self.assertTrue(grade[10] and grade[13] and grade[17])


class _Cursor:
    def __init__(self, linhas): self.linhas = linhas
    def fetchall(self): return self.linhas


class _ConnFalsa:
    """Imita a conexão com o banco só o bastante para testar os feriados."""
    def __init__(self, guardados=()):
        self.guardados = list(guardados)
        self.inseridos = []

    def execute(self, sql, params=()):
        if sql.lstrip().startswith("SELECT"):
            return _Cursor([{"data": d} for d in self.guardados])
        self.inseridos.append(params)
        return _Cursor([])


class TestFeriados(unittest.TestCase):
    def test_lista_de_reserva_2026(self):
        f = feriados_reserva(2026)
        for dia in (date(2026, 1, 1), date(2026, 2, 17), date(2026, 4, 3), date(2026, 6, 4), date(2026, 12, 25)):
            self.assertIn(dia, f)
        self.assertEqual(date(2027, 3, 26) in feriados_reserva(2027), True)  # Sexta-feira Santa 2027

    def test_usa_o_cache_do_banco(self):
        def nao_deve_chamar(ano): raise AssertionError("não deveria chamar a internet")
        conn = _ConnFalsa(guardados=[date(2026, 1, 1)])
        self.assertEqual(feriados_do_ano(conn, 2026, buscar=nao_deve_chamar), {date(2026, 1, 1)})

    def test_busca_na_brasilapi_e_salva(self):
        conn = _ConnFalsa()
        resposta = lambda ano: [{"date": "2026-01-01", "name": "Confraternização Universal", "type": "national"}]
        self.assertEqual(feriados_do_ano(conn, 2026, buscar=resposta), {date(2026, 1, 1)})
        self.assertEqual(len(conn.inseridos), 1)

    def test_sem_internet_usa_reserva_e_nao_salva(self):
        def falha(ano): raise OSError("sem internet")
        conn = _ConnFalsa()
        self.assertIn(date(2026, 12, 25), feriados_do_ano(conn, 2026, buscar=falha))
        self.assertEqual(conn.inseridos, [])


if __name__ == "__main__":
    unittest.main()
