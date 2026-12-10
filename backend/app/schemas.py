"""Schemas: descrevem o formato dos dados que a API recebe.

O FastAPI usa estas classes para validar o JSON enviado e para montar
a documentação automática em /docs.
"""
from datetime import date

from pydantic import BaseModel, EmailStr, Field


class CadastroEntrada(BaseModel):
    nome: str = Field(max_length=120)
    email: EmailStr
    cpf: str
    cep: str
    rua: str
    numero: str
    bairro: str
    cidade: str
    uf: str = Field(min_length=2, max_length=2)
    senha: str = Field(max_length=72)  # o bcrypt aceita no máximo 72 caracteres
    confirmar_senha: str = Field(max_length=72)


class LoginEntrada(BaseModel):
    email: str
    senha: str


class AgendamentoEntrada(BaseModel):
    servico_id: int
    data: date                       # formato AAAA-MM-DD
    hora: int = Field(ge=0, le=23)   # hora em que começa o atendimento (ex.: 14)
    pessoas: int = Field(default=1, ge=1, le=2)
