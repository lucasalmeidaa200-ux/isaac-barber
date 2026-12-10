"""Configurações do projeto: lê os valores do arquivo .env."""
import os
from dotenv import load_dotenv

load_dotenv()  # carrega as variáveis do arquivo .env para o programa


def _obrigatoria(nome: str) -> str:
    """Busca uma variável que precisa existir; se faltar, avisa com uma mensagem clara."""
    valor = os.getenv(nome)
    if not valor:
        raise RuntimeError(f"A variável {nome} não foi encontrada no arquivo .env")
    return valor


# Dados de conexão com o PostgreSQL
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "isaac_barber")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = _obrigatoria("DB_PASSWORD")

# Segurança do login (JWT)
JWT_SECRET = _obrigatoria("JWT_SECRET")
JWT_EXPIRA_DIAS = int(os.getenv("JWT_EXPIRA_DIAS", "15"))

# Endereços do front-end que podem acessar a API (CORS)
ORIGENS_PERMITIDAS = [
    o.strip() for o in os.getenv("ORIGENS_PERMITIDAS", "http://127.0.0.1:5500").split(",")
]
