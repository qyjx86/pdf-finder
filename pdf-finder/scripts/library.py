"""Keep a small, local catalog of selected Dharma text editions."""

import argparse
from bisect import bisect_right
from contextlib import closing
import json
from itertools import accumulate
import os
from pathlib import Path
import sqlite3
import sys
import unicodedata
from urllib.parse import urlsplit


DEFAULT_CATALOG = Path.home() / "Documents" / "Codex" / "dharma-library.sqlite3"
FIELDS = ("title", "author", "tradition", "edition", "language", "location", "source", "file")
SCHEMA = """
CREATE TABLE IF NOT EXISTS editions (
    id INTEGER PRIMARY KEY,
    identity TEXT NOT NULL UNIQUE,
    metadata TEXT NOT NULL,
    search_text TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


def compact(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(char for char in normalized
                   if unicodedata.category(char)[0] in ("L", "M", "N"))


def source_url(value):
    url = urlsplit(value.strip())
    if url.scheme not in ("https", "http") or not url.hostname or url.username is not None:
        raise argparse.ArgumentTypeError("provide a public HTTP(S) source URL without credentials")
    return value.strip()


def entry_from_args(args):
    info = {field: (getattr(args, field) or "").strip() for field in FIELDS}
    if not info["title"]:
        raise ValueError("A title is required")
    if info["file"]:
        file = Path(info["file"]).expanduser().resolve(strict=True)
        if not file.is_file():
            raise ValueError("The local file path must refer to a file")
        info["file"] = str(file)
    if not (info["source"] or info["file"]):
        raise ValueError("Provide a source URL, a local file, or both")
    info["aliases"] = list(dict.fromkeys(x.strip() for x in args.alias if x.strip()))
    return info


def entry_identity(info):
    location = " ".join(unicodedata.normalize("NFKC", info["location"]).casefold().split())
    if info["source"]:
        # An anthology URL can contain several works or editions.
        return json.dumps(["source", info["source"], location], ensure_ascii=False)
    return json.dumps(["file", os.path.normcase(info["file"]), location], ensure_ascii=False)


def result_row(row):
    info = json.loads(row["metadata"])
    info["id"] = row["id"]
    info["updated_at_utc"] = row["updated_at"]
    if info["file"]:
        info["file_available"] = Path(info["file"]).is_file()
    return info


def add_entry(catalog, info):
    identity = entry_identity(info)
    with closing(sqlite3.connect(catalog, timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        db.execute(SCHEMA)
        old = db.execute("SELECT metadata FROM editions WHERE identity = ?", (identity,)).fetchone()
        if old:
            previous = json.loads(old["metadata"])
            names = [*previous["aliases"], *info["aliases"], previous["title"]]
            info["aliases"] = list(dict.fromkeys(name for name in names if name != info["title"]))
            for field in FIELDS:
                info[field] = info[field] or previous[field]
        search_text = "\x1f".join(compact(value) for value in [
            *(info[field] for field in FIELDS), *info["aliases"],
        ])
        db.execute("""
            INSERT INTO editions (identity, metadata, search_text) VALUES (?, ?, ?)
            ON CONFLICT(identity) DO UPDATE SET
                metadata = excluded.metadata,
                search_text = excluded.search_text,
                updated_at = CURRENT_TIMESTAMP
            WHERE editions.metadata != excluded.metadata
            """, (identity, json.dumps(info, ensure_ascii=False), search_text))
        return result_row(db.execute("SELECT * FROM editions WHERE identity = ?", (identity,)).fetchone())


def search_entries(catalog, query, limit=None):
    if not catalog.exists():
        return []
    terms = list(dict.fromkeys(compact(word) for word in query.split()))
    terms = [term for term in terms if term]
    if query.strip() and not terms:
        raise ValueError("Search requires letters or digits")
    if len(terms) > 50:
        raise ValueError("Use at most 50 distinct search terms")
    conditions = " AND ".join("instr(search_text, ?) > 0" for _ in terms)
    where = " WHERE " + conditions if conditions else ""
    limit_sql = " LIMIT ?" if limit is not None else ""
    parameters = [*terms, limit] if limit is not None else terms
    with closing(sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT * FROM editions" + where + " ORDER BY updated_at DESC, id DESC" + limit_sql,
            parameters,
        )
        return [result_row(row) for row in rows]


def page_excerpt(text, needle):
    lines = [(line.strip(), compact(line)) for line in text.splitlines()]
    lines = [(line, normalized) for line, normalized in lines if normalized]
    offsets = list(accumulate(len(normalized) for _, normalized in lines))
    start = "".join(normalized for _, normalized in lines).find(needle)
    if start < 0:
        return None
    first = bisect_right(offsets, start)
    last = bisect_right(offsets, start + len(needle) - 1)
    return "\n".join(line for line, _ in lines[first:last + 1])


def search_passages(catalog, query, within, limit, ocr=False):
    needle = compact(query)
    if not needle:
        raise ValueError("Passage search requires letters or digits")
    entries = search_entries(catalog, within)
    hits = []
    notices = []
    result = {
        "catalog": str(catalog), "matches": hits, "notices": notices,
        "selected_editions": len(entries), "pages_checked": 0, "stopped_at_limit": False,
        "pages_ocr_attempted": 0,
    }
    if not entries:
        return result
    try:
        import pymupdf
    except ImportError as error:
        raise ValueError("PDF passage search requires PyMuPDF; metadata search works without it") from error
    if ocr:
        from tibetan_ocr import has_tibetan_letters, read_scan_page, require_model

        require_model()

    for entry in entries:
        if not entry["file"]:
            notices.append({"entry": entry, "status": "source_only"})
            continue
        file = Path(entry["file"])
        if not entry["file_available"]:
            notices.append({"entry": entry, "status": "file_missing"})
            continue
        if file.suffix.lower() != ".pdf":
            notices.append({"entry": entry, "status": "not_pdf"})
            continue
        empty_pages = []
        no_tibetan_pages = []
        try:
            with pymupdf.open(file) as document:
                if not document.is_pdf or document.needs_pass:
                    notices.append({"entry": entry, "status": "not_pdf_or_locked"})
                    continue
                metadata = document.metadata or {}
                known_ocr = "uncorrected Tibetan OCR" in (metadata.get("keywords") or "")
                for index, page in enumerate(document, start=1):
                    result["pages_checked"] += 1
                    text = page.get_text()
                    excerpt = page_excerpt(text, needle)
                    used_ocr = False
                    if ocr and excerpt is None and not has_tibetan_letters(text):
                        result["pages_ocr_attempted"] += 1
                        try:
                            recognized = read_scan_page(page)
                        except (OSError, RuntimeError, ValueError, pymupdf.FileDataError) as error:
                            notices.append({
                                "entry": entry, "status": "ocr_failed", "pdf_page": index,
                                "detail": str(error),
                            })
                            continue
                        if recognized:
                            text = recognized
                            used_ocr = True
                            excerpt = page_excerpt(text, needle)
                        elif compact(text):
                            no_tibetan_pages.append(index)
                    if not compact(text):
                        empty_pages.append(index)
                        continue
                    if excerpt is not None:
                        hits.append({
                            "entry": entry,
                            "pdf_page": index,
                            "pdf_label": page.get_label() or None,
                            "known_ocr": known_ocr or used_ocr,
                            "excerpt": excerpt,
                        })
                    if len(hits) == limit:
                        result["stopped_at_limit"] = True
                        break
        except (OSError, RuntimeError, pymupdf.FileDataError) as error:
            notices.append({"entry": entry, "status": "could_not_read_pdf", "detail": str(error)})
        if empty_pages:
            notices.append({"entry": entry, "status": "pages_without_text", "pdf_pages": empty_pages})
        if no_tibetan_pages:
            notices.append({"entry": entry, "status": "no_tibetan_detected", "pdf_pages": no_tibetan_pages})
        if result["stopped_at_limit"]:
            break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG, help="local SQLite index path")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add or update a specific edition")
    for field in FIELDS:
        add.add_argument(
            f"--{field}", required=field == "title", type=source_url if field == "source" else str
        )
    add.add_argument("--alias", action="append", default=[], help="alternate title; repeat as needed")
    search = commands.add_parser("search", help="look up previously saved editions")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--limit", type=int, default=30)
    passage = commands.add_parser("passage", help="find a phrase in saved local PDFs")
    passage.add_argument("phrase")
    passage.add_argument("--within", default="", help="filter editions by their catalog metadata")
    passage.add_argument("--limit", type=int, default=20)
    passage.add_argument("--ocr", action="store_true", help="recognize Tibetan on pages lacking Tibetan text")
    args = parser.parse_args()
    catalog = args.catalog.expanduser().resolve()
    try:
        if args.command == "add":
            entry = entry_from_args(args)
            result = {"catalog": str(catalog), "entry": add_entry(catalog, entry)}
        else:
            if not 1 <= args.limit <= 100:
                parser.error("--limit must be between 1 and 100")
            if args.command == "search":
                result = {"catalog": str(catalog), "entries": search_entries(catalog, args.query, args.limit)}
            else:
                result = search_passages(catalog, args.phrase, args.within, args.limit, ocr=args.ocr)
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(f"法本索引操作失败：{error}")


if __name__ == "__main__":
    main()
