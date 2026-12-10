"""Funções que validam os dados enviados pelo cliente."""
import re


def so_digitos(texto: str) -> str:
    """Remove tudo que não é número. Ex.: '529.982.247-25' vira '52998224725'."""
    return re.sub(r"\D", "", texto or "")


def cpf_valido(cpf: str) -> bool:
    """Confere o CPF pelo cálculo dos dois dígitos verificadores."""
    if len(cpf) != 11 or cpf == cpf[0] * 11:  # tamanho errado ou todos os dígitos iguais
        return False
    for posicao in (9, 10):
        soma = sum(int(cpf[i]) * (posicao + 1 - i) for i in range(posicao))
        digito = (soma * 10 % 11) % 10
        if digito != int(cpf[posicao]):
            return False
    return True


# Regra da senha: mínimo 8 caracteres, 1 maiúscula, 1 número e 1 caractere especial
_REGRA_SENHA = re.compile(r"^(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$")


def senha_valida(senha: str) -> bool:
    return bool(_REGRA_SENHA.match(senha))
