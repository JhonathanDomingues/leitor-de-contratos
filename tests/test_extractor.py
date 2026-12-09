from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from extractor.api import app
from extractor.pii import mask_cnpj, mask_cpf, mask_email, redact_text
from extractor.pipeline import extract
from extractor.validators import is_valid_cnpj, is_valid_cpf

SAMPLE = (Path(__file__).resolve().parent.parent / "samples" / "contrato_exemplo.txt").read_text(encoding="utf-8")


def test_validadores():
    assert is_valid_cpf("111.444.777-35")
    assert not is_valid_cpf("111.444.777-36")
    assert not is_valid_cpf("111.111.111-11")
    assert is_valid_cnpj("11.222.333/0001-81")
    assert not is_valid_cnpj("11.222.333/0001-82")
    assert not is_valid_cnpj("00000000000000")


def test_mascaras():
    assert mask_cpf("111.444.777-35") == "***.***.***-35"
    assert mask_cnpj("11.222.333/0001-81") == "**.***.***/0001-81"
    assert mask_email("joao.silva@alfa.example") == "j***@alfa.example"


def test_extracao_completa():
    data = extract(SAMPLE)
    assert data.value_brl == Decimal("48000.00")
    assert data.start_date == date(2026, 2, 1)
    assert data.term_months == 12
    assert data.penalty_percent == Decimal("10")
    assert data.jurisdiction == "São Paulo"
    assert [p.role for p in data.parties] == ["CONTRATANTE", "CONTRATADA"]
    assert data.parties[0].document_masked == "**.***.***/0001-81"


def test_documento_invalido_gera_alerta():
    data = extract(SAMPLE)
    # o CNPJ da contratada no exemplo tem dígito verificador inválido de propósito
    assert [p.document_valid for p in data.parties] == [True, False]
    assert any("inválido" in w for w in data.warnings)


def test_saida_nunca_contem_documento_completo():
    saida = extract(SAMPLE).model_dump_json()
    for bruto in ("11.222.333/0001-81", "111.444.777-35", "joao.silva@alfa.example"):
        assert bruto not in saida


def test_redact_text_remove_dados_pessoais():
    limpo = redact_text(SAMPLE)
    for bruto in ("11.222.333/0001-81", "111.444.777-35", "joao.silva@alfa.example"):
        assert bruto not in limpo
    assert "***.***.***-35" in limpo


def test_campos_ausentes_viram_alertas():
    data = extract("Documento qualquer sem nenhum dos campos esperados do contrato.")
    assert "Nenhuma parte identificada" in data.warnings
    assert "Campo não encontrado: valor" in data.warnings


def test_api():
    with TestClient(app) as client:
        r = client.post("/extract", json={"text": SAMPLE})
        assert r.status_code == 200 and r.json()["term_months"] == 12
        assert "111.444.777-35" not in client.post("/redact", json={"text": SAMPLE}).text
        assert client.post("/extract", json={"text": "curto"}).status_code == 422
