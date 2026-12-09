"""API HTTP. O texto recebido não é armazenado nem registrado em log."""
from fastapi import FastAPI
from pydantic import BaseModel, Field

from .models import ContractData
from .pii import redact_text
from .pipeline import extract

app = FastAPI(title="Extrator de Contratos com LGPD", version="1.0.0")


class ExtractRequest(BaseModel):
    text: str = Field(min_length=20, max_length=200_000)


class RedactResponse(BaseModel):
    text: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/extract", response_model=ContractData)
def extract_endpoint(req: ExtractRequest) -> ContractData:
    return extract(req.text)


@app.post("/redact", response_model=RedactResponse)
def redact_endpoint(req: ExtractRequest) -> RedactResponse:
    return RedactResponse(text=redact_text(req.text))
