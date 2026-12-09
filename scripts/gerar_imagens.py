"""Gera as imagens do README a partir da API rodando de verdade.

Uso (com a API no ar em outro terminal: `uvicorn extractor.api:app`):

    pip install playwright && playwright install chromium
    python scripts/gerar_imagens.py [--base-url http://localhost:8000]

Saídas:
    docs/extracao.png  contrato de exemplo ao lado do JSON devolvido por POST /extract
    docs/redact.png    texto original ao lado do texto devolvido por POST /redact
"""
from __future__ import annotations

import argparse
import html
import json
import re
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SAMPLE = ROOT / "samples" / "contrato_exemplo.txt"

# Regex apenas para colorir a imagem; quem extrai e mascara de fato é a API.
PII_ORIGINAL = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}|[\w.]+@[\w.]+\.\w+")
PII_MASCARADO = re.compile(r"\*\*\.\*\*\*\.\*\*\*/\d{4}-\d{2}|\*\*\*\.\*\*\*\.\*\*\*-\d{2}|\w\*\*\*@[\w.]+\.\w+")

CSS = """
body { margin:0; padding:32px; background:#f6f8fa; font:16px/1.5 system-ui, sans-serif; color:#1f2328; width:1336px; }
h1 { font-size:24px; margin:0 0 4px; } .sub { color:#59636e; margin:0 0 20px; }
.grid { display:grid; grid-template-columns: 1fr 1fr; gap:20px; align-items:start; }
.card { background:#fff; border:1px solid #d1d9e0; border-radius:10px; padding:18px 20px; }
h2 { font-size:14px; text-transform:uppercase; letter-spacing:.04em; color:#59636e; margin:0 0 12px; }
pre { margin:0; font:14px/1.6 ui-monospace, 'DejaVu Sans Mono', monospace; white-space:pre-wrap; word-break:break-word; }
.pii { background:#ffebe9; color:#82071e; border-radius:3px; padding:0 2px; }
.ok { background:#dafbe1; color:#116329; border-radius:3px; padding:0 2px; }
.k { color:#0550ae; } .s { color:#0a3069; } .n { color:#953800; } .b { color:#8250df; font-weight:bold; }
.warn { background:#fff8c5; } .q { font-family:ui-monospace, monospace; background:#eff2f5; padding:2px 6px; border-radius:4px; }
"""


def post_json(base_url: str, path: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        base_url + path,
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status, json.loads(resp.read())


def marcar(texto: str, regex: re.Pattern, classe: str) -> str:
    partes, ultimo = [], 0
    for m in regex.finditer(texto):
        partes += [html.escape(texto[ultimo : m.start()]), f"<span class='{classe}'>{html.escape(m.group())}</span>"]
        ultimo = m.end()
    return "".join(partes) + html.escape(texto[ultimo:])


def colorir_json(dados: dict) -> str:
    """Realce simples de sintaxe para o JSON já formatado."""
    saida = []
    for linha in json.dumps(dados, ensure_ascii=False, indent=2).splitlines():
        esc = html.escape(linha)
        esc = re.sub(r"^(\s*)(&quot;[^&]*?&quot;)(:)", r"\1<span class='k'>\2</span>\3", esc)
        esc = re.sub(r"(: |^\s*)(&quot;.*&quot;)(,?)$", r"\1<span class='s'>\2</span>\3", esc)
        esc = re.sub(r": (-?\d+(?:\.\d+)?)(,?)$", r": <span class='n'>\1</span>\2", esc)
        esc = re.sub(r": (true|false|null)(,?)$", r": <span class='b'>\1</span>\2", esc)
        if "dígito verificador inválido" in linha or '"document_valid": false' in linha:
            esc = f"<span class='warn'>{esc}</span>"
        saida.append(esc)
    return "\n".join(saida)


def capturar(page, corpo_html: str, destino: Path) -> None:
    page.set_content(f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{corpo_html}</body></html>")
    page.locator("body").screenshot(path=str(destino))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    DOCS.mkdir(exist_ok=True)

    texto = SAMPLE.read_text(encoding="utf-8")
    st_extract, extraido = post_json(args.base_url, "/extract", {"text": texto})
    st_redact, mascarado = post_json(args.base_url, "/redact", {"text": texto})

    extracao = f"""
      <h1>Do contrato em texto para dados estruturados e validados</h1>
      <p class="sub">POST /extract com <span class="q">samples/contrato_exemplo.txt</span> &rarr; HTTP {st_extract}
        &nbsp;·&nbsp; em vermelho, os dados pessoais do original; em amarelo, o alerta de CNPJ inválido</p>
      <div class="grid">
        <div class="card"><h2>Entrada: contrato de exemplo (fictício)</h2><pre>{marcar(texto.strip(), PII_ORIGINAL, "pii")}</pre></div>
        <div class="card"><h2>Saída: JSON devolvido pela API</h2><pre>{colorir_json(extraido)}</pre></div>
      </div>"""

    redact = f"""
      <h1>Mascaramento de dados pessoais (LGPD)</h1>
      <p class="sub">POST /redact &rarr; HTTP {st_redact} &nbsp;·&nbsp; mesmo resultado de
        <span class="q">python -m extractor samples/contrato_exemplo.txt --redact</span></p>
      <div class="grid">
        <div class="card"><h2>Antes: texto original</h2><pre>{marcar(texto.strip(), PII_ORIGINAL, "pii")}</pre></div>
        <div class="card"><h2>Depois: texto mascarado</h2><pre>{marcar(mascarado["text"].strip(), PII_MASCARADO, "ok")}</pre></div>
      </div>"""

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=2)
        capturar(page, extracao, DOCS / "extracao.png")
        capturar(page, redact, DOCS / "redact.png")
        browser.close()
    print("ok:", DOCS / "extracao.png", DOCS / "redact.png")


if __name__ == "__main__":
    main()
