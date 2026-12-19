"""Inspect a local PDF without changing it."""

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys


class PDFCheckError(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


@contextmanager
def open_pdf(path, *, allow_repaired=False):
    try:
        import pymupdf
    except ImportError as error:
        raise PDFCheckError("parser_unavailable", "PDF validation requires PyMuPDF") from error
    try:
        with pymupdf.open(path) as document:
            if not document.is_pdf:
                raise PDFCheckError("not_pdf", "The file is not a PDF")
            if document.needs_pass:
                raise PDFCheckError("locked", "A password is required to open this PDF")
            if document.page_count < 1:
                raise PDFCheckError("invalid_pdf", "PDF has no readable pages")
            if document.is_repaired and not allow_repaired:
                raise PDFCheckError("repaired_pdf", "PDF required repair. Check the source before using it")
            yield document
    except (OSError, pymupdf.FileNotFoundError) as error:
        raise PDFCheckError("file_unavailable", f"Cannot read {path}: {error}") from error
    except (RuntimeError, pymupdf.FileDataError) as error:
        raise PDFCheckError("invalid_pdf", f"Cannot parse {path} as a PDF: {error}") from error


def inspect_pdf(path, pages=None):
    with open_pdf(path, allow_repaired=True) as document:
        page_count = document.page_count
        samples = []
        for number in sorted(set(pages or (1, page_count))):
            if not 1 <= number <= page_count:
                raise PDFCheckError("invalid_page", f"PDF page {number} is outside 1–{page_count}")
            page = document.load_page(number - 1)
            samples.append({
                "pdf_page": number,
                "label": page.get_label(),
                "has_extractable_text": bool(page.get_text().strip()),
            })
        status = "repaired_pdf" if document.is_repaired else "readable_pdf"
        return {"status": status, "page_count": page_count, "sampled_pages": samples}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__ + " 只读检查本地 PDF。")
    parser.add_argument("file", type=Path, help="local PDF / 本地 PDF")
    parser.add_argument("--page", type=int, action="append", help="PDF reader page to sample, starting at 1 / 要抽查的阅读器页码，从 1 开始")
    args = parser.parse_args()
    try:
        result = inspect_pdf(args.file, args.page)
    except PDFCheckError as error:
        result = {"status": error.status, "message": str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "readable_pdf" else 1


if __name__ == "__main__":
    sys.exit(main())
