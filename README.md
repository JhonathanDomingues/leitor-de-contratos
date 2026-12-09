# Extrator de Contratos com LGPD

Pipeline que transforma o texto de um contrato em **dados estruturados e validados**, mascarando dados pessoais na saída. Automatiza uma tarefa que, feita à mão, consome horas de digitação e conferência.

> O contrato em `samples/` é **fictício**. Os CPF/CNPJ de exemplo foram escolhidos só para passar (ou falhar de propósito) na validação.

```mermaid
flowchart LR
    IN(["Contrato<br/>.txt ou .pdf"]) --> RD["Leitura<br/>(pypdf opcional)"]
    RD --> EX["Extração por regex<br/>partes, valor, datas,<br/>prazo, multa, foro"]
    EX --> VA{"Validação<br/>dígitos de CPF/CNPJ"}
    VA -- "inválido ou ausente" --> W["warnings"]
    VA --> MK["Mascaramento<br/>CPF/CNPJ (LGPD)"]
    MK --> OUT(["ContractData<br/>JSON tipado"])
    W --> OUT
    RD -. "--redact / POST /redact" .-> RT(["Texto com CPF, CNPJ<br/>e e-mail mascarados"])
```

![Contrato de exemplo à esquerda, com CNPJ, CPF e e-mail destacados, e à direita o JSON devolvido pela API: partes com documentos mascarados, valor 48000.00, início 2026-02-01, prazo de 12 meses, multa de 10%, foro São Paulo e um alerta de CNPJ com dígito verificador inválido](docs/extracao.png)

## O que faz

- Extrai partes, valor, data de início, prazo, multa e foro.
- Valida CPF e CNPJ pelo **dígito verificador** e gera alertas (`warnings`) para documentos inválidos e campos ausentes, em vez de falhar em silêncio.
- **Minimização de dados (LGPD):** a saída traz apenas CPF/CNPJ mascarados (`**.***.***/0001-81`); o endpoint `/redact` devolve o texto com CPF, CNPJ e e-mail mascarados.
- Modelo de saída tipado com Pydantic (`Decimal` para dinheiro, `date` para datas).
- API FastAPI que **não armazena nem registra** o texto recebido, além de CLI.

## Como rodar

```bash
pip install -r requirements.txt
pytest -q

python -m extractor samples/contrato_exemplo.txt            # JSON estruturado
python -m extractor samples/contrato_exemplo.txt --redact   # texto mascarado
uvicorn extractor.api:app --reload                          # API
```

Saída de `--redact` (ou `POST /redact`) para o contrato de exemplo:

![Texto original do contrato ao lado do texto mascarado: os CNPJs viram **.***.***/0001-81 e **.***.***/0001-62, o CPF vira ***.***.***-35 e o e-mail vira j***@alfa.example; o restante do contrato fica intacto](docs/redact.png)

```bash
curl -s localhost:8000/extract -H 'content-type: application/json' \
  -d "{\"text\": $(python -c 'import json;print(json.dumps(open("samples/contrato_exemplo.txt").read()))')}"
```

As imagens desta página são geradas a partir da API rodando: com o servidor no ar, execute `python scripts/gerar_imagens.py` (requer `pip install playwright && playwright install chromium`).

## Estrutura

| Arquivo | Responsabilidade |
|---|---|
| `extractor/pipeline.py` | Extração por regex e montagem do resultado |
| `extractor/validators.py` | Dígitos verificadores de CPF e CNPJ |
| `extractor/pii.py` | Mascaramento de dados pessoais |
| `extractor/models.py` | Esquema de saída (Pydantic) |
| `extractor/api.py` / `__main__.py` | API HTTP e CLI |

## Limitações e próximos passos

- Regex funciona bem em contratos com redação padronizada. Para redações variadas, o próximo passo é um LLM com **saída estruturada** (usando o modelo `ContractData` como esquema) e a validação deste projeto como segunda barreira.
- PDFs com texto são lidos com `pypdf` (opcional). PDFs escaneados precisam de **OCR** (por exemplo Tesseract) antes desta etapa.
- Valida apenas CNPJ numérico; o CNPJ alfanumérico adotado pela Receita Federal ainda não é coberto.
- Não há identificação de nomes de pessoas em texto livre; isso exigiria NER.

## Licença

MIT
# leitor-de-contratos
