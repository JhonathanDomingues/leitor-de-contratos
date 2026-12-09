"""Mascaramento de dados pessoais (LGPD: minimização na saída)."""
from __future__ import annotations

import re

CNPJ_RE = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")
CPF_RE = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")


def mask_cpf(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    return f"***.***.***-{digits[-2:]}"


def mask_cnpj(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    return f"**.***.***/{digits[8:12]}-{digits[12:]}"


def mask_email(value: str) -> str:
    return EMAIL_RE.sub(lambda m: f"{m.group(1)}***@{m.group(2)}", value)


def redact_text(text: str) -> str:
    """Mascara CNPJ, CPF e e-mail em texto livre. CNPJ vem antes para não ser lido como CPF."""
    text = CNPJ_RE.sub(lambda m: mask_cnpj(m.group()), text)
    text = CPF_RE.sub(lambda m: mask_cpf(m.group()), text)
    return mask_email(text)
