"""Extração de campos de contratos em texto (regex + validação + mascaramento)."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from .models import ContractData, Party
from .pii import mask_cnpj, mask_cpf
from .validators import is_valid_cnpj, is_valid_cpf

PARTY_RE = re.compile(
    r"(?P<role>CONTRATANTE|CONTRATADA|CONTRATADO|LOCADOR|LOCATÁRIO)\s*:\s*"
    r"(?P<name>[^,\n]+),[^\n]*?(?P<kind>CNPJ|CPF)[^\d\n]{0,20}(?P<num>[\d./-]{11,18})"
)
VALUE_RE = re.compile(r"[Vv]alor[^R\n]{0,60}R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})")
START_RE = re.compile(r"(?:in[ií]cio|a partir de)[^\d\n]{0,20}(\d{2})/(\d{2})/(\d{4})", re.IGNORECASE)
TERM_RE = re.compile(r"(?:prazo|vig[eê]ncia)[^\d\n]{0,40}(\d{1,3})\s*(?:\([^)]*\)\s*)?meses", re.IGNORECASE)
PENALTY_RE = re.compile(r"multa[^%\n]{0,80}?(\d{1,3}(?:,\d+)?)\s*%", re.IGNORECASE)
JURISDICTION_RE = re.compile(r"[Ff]oro\s+(?:da\s+comarca|da\s+cidade|de)\s+(?:de\s+)?([A-ZÀ-Ú][A-Za-zÀ-ú ]+?)\s*[,.]")


def read_text(path: str | Path) -> str:
    """Lê .txt ou .pdf (PDF exige `pip install pypdf`; PDFs escaneados exigem OCR antes)."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("Para ler PDF instale: pip install pypdf") from exc
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8")


def _brl(text: str) -> Decimal:
    return Decimal(text.replace(".", "").replace(",", "."))


def extract(text: str) -> ContractData:
    data = ContractData()

    for m in PARTY_RE.finditer(text):
        kind, num = m["kind"], m["num"]
        valid = is_valid_cnpj(num) if kind == "CNPJ" else is_valid_cpf(num)
        masked = mask_cnpj(num) if kind == "CNPJ" else mask_cpf(num)
        data.parties.append(
            Party(role=m["role"], name=m["name"].strip(), document_type=kind, document_masked=masked, document_valid=valid)
        )
        if not valid:
            data.warnings.append(f"{kind} de {m['name'].strip()} com dígito verificador inválido")

    if m := VALUE_RE.search(text):
        data.value_brl = _brl(m.group(1))
    if m := START_RE.search(text):
        day, month, year = (int(g) for g in m.groups())
        try:
            data.start_date = date(year, month, day)
        except ValueError:
            data.warnings.append(f"Data de início inválida: {m.group(0).strip()}")
    if m := TERM_RE.search(text):
        data.term_months = int(m.group(1))
    if m := PENALTY_RE.search(text):
        data.penalty_percent = Decimal(m.group(1).replace(",", "."))
    if m := JURISDICTION_RE.search(text):
        data.jurisdiction = m.group(1).strip()

    expected = {"value_brl": "valor", "start_date": "data de início", "term_months": "prazo", "jurisdiction": "foro"}
    for attr, label in expected.items():
        if getattr(data, attr) is None:
            data.warnings.append(f"Campo não encontrado: {label}")
    if not data.parties:
        data.warnings.append("Nenhuma parte identificada")
    return data
