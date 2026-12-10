"""Segurança: criptografia de senha (bcrypt) e login com token (JWT)."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import config
from app.banco import obter_conexao


def gerar_hash(senha: str) -> str:
    """Transforma a senha em um hash. A senha original nunca é guardada."""
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def conferir_senha(senha: str, hash_salvo: str) -> bool:
    """Compara a senha digitada com o hash guardado no banco."""
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), hash_salvo.encode("utf-8"))
    except ValueError:
        return False


def criar_token(usuario_id: int) -> str:
    """Cria o token de login. Ele expira em 15 dias, quando o app pede login de novo."""
    dados = {
        "sub": str(usuario_id),  # "sub" = a quem pertence o token
        "exp": datetime.now(timezone.utc) + timedelta(days=config.JWT_EXPIRA_DIAS),
    }
    return jwt.encode(dados, config.JWT_SECRET, algorithm="HS256")


# Lê o cabeçalho "Authorization: Bearer <token>" enviado pelo front-end
_leitor_token = HTTPBearer(auto_error=False)


def usuario_atual(
    credenciais: HTTPAuthorizationCredentials | None = Depends(_leitor_token),
    conn=Depends(obter_conexao),
) -> dict:
    """Descobre quem está logado a partir do token. Use nas rotas protegidas."""
    if credenciais is None:
        raise HTTPException(401, "Faça login para continuar.")
    try:
        dados = jwt.decode(credenciais.credentials, config.JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Sua sessão expirou. Faça login novamente.")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Login inválido. Faça login novamente.")

    usuario = conn.execute(
        "SELECT id, nome, email, papel FROM usuarios WHERE id = %s", (int(dados["sub"]),)
    ).fetchone()
    if usuario is None:
        raise HTTPException(401, "Usuário não encontrado. Faça login novamente.")
    return usuario
