"""Ponto de entrada da API do Isaac Barber.

Para rodar (dentro da pasta backend, com o ambiente virtual ativo):
    uvicorn app.main:app --reload
Documentação interativa: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.banco import obter_conexao, pool
from app.rotas import agendamentos, auth


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Abre as conexões com o banco ao ligar o servidor e fecha ao desligar."""
    pool.open(wait=True, timeout=10)  # se o banco estiver inacessível, falha aqui com erro claro
    yield
    pool.close()


app = FastAPI(title="Isaac Barber API", version="0.2.0", lifespan=ciclo_de_vida)

# CORS: permite que o front-end (Live Server, porta 5500) converse com esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ORIGENS_PERMITIDAS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra as rotas de autenticação (/auth/cadastro, /auth/login, /auth/eu)
app.include_router(auth.router)

# Registra as rotas de agendamento (/servicos, /horarios, /agendamentos...)
app.include_router(agendamentos.router)


@app.get("/saude", tags=["Sistema"])
def saude(conn=Depends(obter_conexao)):
    """Teste rápido: se responder 'ok', o servidor e o banco estão funcionando."""
    conn.execute("SELECT 1")
    return {"status": "ok"}
