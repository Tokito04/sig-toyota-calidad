"""python -m scripts.inspect_pdf_e2 documento.pdf --source-url https://... --rights-reviewed"""
import argparse
from pathlib import Path
from src.extract.pdf_context import inspect_pdf, save_metadata

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--rights-reviewed", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("data/interim/e2/pdf_metadata.json"))
    args = parser.parse_args()
    metadata = inspect_pdf(args.file, args.source_url, args.rights_reviewed)
    save_metadata(metadata, args.out)
    print(f"PDF: {metadata['pages']} páginas; texto extraíble: {metadata['pages_with_extractable_text']}")

if __name__ == "__main__":
    main()
