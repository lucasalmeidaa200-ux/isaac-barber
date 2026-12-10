"""Rotas de autenticação: cadastro, login e 'quem sou eu'."""
import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.banco import obter_conexao
from app.schemas import CadastroEntrada, LoginEntrada
from app.seguranca import conferir_senha, criar_token, gerar_hash, usuario_atual
from app.validacoes import cpf_valido, senha_valida, so_digitos

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/cadastro", status_code=201)
def cadastrar(dados: CadastroEntrada, conn=Depends(obter_conexao)):
    """Cria a conta do cliente e já deixa ele logado."""
    # Limpa e padroniza os dados recebidos
    nome = dados.nome.strip()
    email = str(dados.email).lower()
    cpf = so_digitos(dados.cpf)
    cep = so_digitos(dados.cep)
    rua, numero = dados.rua.strip(), dados.numero.strip()
    bairro, cidade = dados.bairro.strip(), dados.cidade.strip()
    uf = dados.uf.strip().upper()

    # Regras de validação (as mesmas do front-end, agora garantidas no servidor)
    if len(nome.split()) < 2:
        raise HTTPException(400, "Informe o nome completo.")
    if not cpf_valido(cpf):
        raise HTTPException(400, "CPF inválido.")
    if len(cep) != 8 or not all([rua, numero, bairro, cidade]):
        raise HTTPException(400, "Preencha o endereço completo (CEP, rua, bairro, cidade e número).")
    if not senha_valida(dados.senha):
        raise HTTPException(
            400, "A senha precisa ter no mínimo 8 caracteres, 1 maiúscula, 1 número e 1 caractere especial."
        )
    if dados.senha != dados.confirmar_senha:
        raise HTTPException(400, "As senhas não conferem.")

    # Salva no banco. Se e-mail ou CPF já existirem, o PostgreSQL recusa (UniqueViolation)
    try:
        usuario = conn.execute(
            """
            INSERT INTO usuarios
                (nome, email, cpf, senha_hash, provedor, cep, rua, numero, bairro, cidade, uf)
            VALUES (%s, %s, %s, %s, 'local', %s, %s, %s, %s, %s, %s)
            RETURNING id, nome, email, papel
            """,
            (nome, email, cpf, gerar_hash(dados.senha), cep, rua, numero, bairro, cidade, uf),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Já existe uma conta com este e-mail ou CPF.")

    return {"token": criar_token(usuario["id"]), "usuario": usuario}


@router.post("/login")
def entrar(dados: LoginEntrada, conn=Depends(obter_conexao)):
    """Confere e-mail e senha e devolve o token de login."""
    usuario = conn.execute(
        "SELECT id, nome, email, papel, senha_hash FROM usuarios WHERE email = %s",
        (dados.email.strip().lower(),),
    ).fetchone()

    # Mesma mensagem para e-mail inexistente ou senha errada (não revela qual deles errou).
    # Contas criadas com Google não têm senha_hash e não entram por aqui.
    if not usuario or not usuario["senha_hash"] or not conferir_senha(dados.senha, usuario["senha_hash"]):
        raise HTTPException(401, "E-mail ou senha incorretos.")

    usuario.pop("senha_hash")  # nunca devolvemos o hash para o front-end
    return {"token": criar_token(usuario["id"]), "usuario": usuario}


@router.get("/eu")
def quem_sou_eu(usuario=Depends(usuario_atual)):
    """Rota protegida: devolve os dados de quem está logado (o token precisa ser válido)."""
    return usuario
