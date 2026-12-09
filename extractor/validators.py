"""Validação de CPF e CNPJ pelo dígito verificador."""
from __future__ import annotations

import re


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def is_valid_cpf(value: str) -> bool:
    d = only_digits(value)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        total = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (total * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def _cnpj_digit(base: str) -> int:
    weights = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    if len(base) == 13:
        weights = [6] + weights
    total = sum(int(x) * w for x, w in zip(base, weights))
    rest = total % 11
    return 0 if rest < 2 else 11 - rest


def is_valid_cnpj(value: str) -> bool:
    d = only_digits(value)
    if len(d) != 14 or d == d[0] * 14:
        return False
    return int(d[12]) == _cnpj_digit(d[:12]) and int(d[13]) == _cnpj_digit(d[:13])
