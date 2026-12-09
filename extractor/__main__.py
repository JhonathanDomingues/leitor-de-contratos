"""CLI: python -m extractor contrato.txt [--redact]"""
import argparse
import sys

from .pii import redact_text
from .pipeline import extract, read_text


def main() -> int:
    parser = argparse.ArgumentParser(prog="extractor", description="Extrai campos de um contrato (.txt ou .pdf)")
    parser.add_argument("file")
    parser.add_argument("--redact", action="store_true", help="imprime o texto com dados pessoais mascarados")
    args = parser.parse_args()

    text = read_text(args.file)
    print(redact_text(text) if args.redact else extract(text).model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
