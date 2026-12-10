"""Conexão com o PostgreSQL.

Usamos um "pool": um grupo de conexões abertas e reaproveitadas,
o que é mais rápido do que abrir uma conexão nova a cada requisição.
"""
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config

# Monta o texto de conexão (make_conninfo cuida de símbolos especiais na senha)
_conninfo = make_conninfo(
    host=config.DB_HOST,
    port=config.DB_PORT,
    dbname=config.DB_NAME,
    user=config.DB_USER,
    password=config.DB_PASSWORD,
)

# dict_row faz cada linha do banco voltar como dicionário: {"nome": "Maria", ...}
# open=False: o pool só é aberto quando o servidor inicia (veja main.py)
pool = ConnectionPool(
    _conninfo, min_size=1, max_size=5, kwargs={"row_factory": dict_row}, open=False
)


def obter_conexao():
    """Entrega uma conexão para a rota usar e a devolve ao pool no final.

    Se a rota terminar sem erro, as alterações são salvas (commit).
    Se der erro, tudo é desfeito (rollback).
    """
    with pool.connection() as conn:
        yield conn
