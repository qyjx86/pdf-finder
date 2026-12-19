"""Keep a small, local catalog of selected document editions."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
import hashlib
import json
from itertools import accumulate
import os
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

from pdf_check import PDFCheckError, open_pdf


DEFAULT_CATALOG = Path.home() / "Documents" / "Codex" / "dharma-library.sqlite3"
PDF_CATALOG = DEFAULT_CATALOG.with_name("pdf-library.sqlite3")
FIELDS = ("title", "author", "translator", "tradition", "edition", "language",
          "kind", "identifier", "location", "source", "file")
VERSION_FIELDS = ("author", "translator", "tradition", "edition", "language", "identifier")
NUMBER_TOKEN = re.compile(r"\d+(?:[.,]\d+)*")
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


# Check parameter names, not arbitrary substrings of document titles or paths.
PRIVATE_PARAMETERS = {
    "token", "accesstoken", "refreshtoken", "idtoken", "authtoken", "downloadtoken",
    "securitytoken", "sharetoken", "jwt", "bearer", "apikeyid", "privatekey", "auth", "authorization", "authkey",
    "password", "passwd", "secret", "clientsecret", "apikey", "accesskey", "key",
    "session", "sessionid", "sid", "phpsessid", "jsessionid", "signature", "sig",
    "xamzsignature", "xamzcredential", "xamzsecuritytoken", "awsaccesskeyid",
    "xgoogsignature", "xgoogcredential", "googleaccessid", "keypairid",
}
SOURCE_ERROR = "Use a stable public HTTP(S) page without credentials, access tokens or signatures"


def source_url(value):
    value = value.strip()
    try:
        url = urlsplit(value)
        valid = (url.scheme in ("https", "http") and url.hostname and url.username is None)
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(SOURCE_ERROR)
    # Include fragment parameters and encoded redirect targets. Never rewrite
    # a signed link into an unverified URL by dropping part of it.
    params = url.query + "#" + url.fragment
    for _ in range(2):
        params = unquote(params)
    for pair in re.split(r"[?&#;]", params):
        name, sep, _ = pair.partition("=")
        if sep and compact(name) in PRIVATE_PARAMETERS:
            raise ValueError(SOURCE_ERROR)
    return value


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def entry_from_args(args):
    info = {field: (getattr(args, field) or "").strip() for field in FIELDS}
    if not info["title"] and args.id is None:
        raise ValueError("Provide a title for a new record")
    if info["file"]:
        file = Path(info["file"]).expanduser().resolve(strict=True)
        if not file.is_file():
            raise ValueError("The local file path must refer to a file")
        info["file"] = str(file)
    if not (info["source"] or info["file"] or args.id is not None):
        raise ValueError("Provide a source URL, a local file, or both")
    if args.pages:
        first, last = args.pages
        if not 1 <= first <= last:
            raise ValueError("--pages requires ascending positive PDF reader page numbers")
        info["pdf_pages"] = [first, last]
    info["aliases"] = list(dict.fromkeys(x.strip() for x in args.alias if x.strip()))
    return info


def same_file(first, second):
    return bool(first and second and os.path.normcase(first) == os.path.normcase(second))


def conflicting_version(previous, incoming):
    return any(previous.get(field) and incoming[field]
               and normalized(previous[field]) != normalized(incoming[field])
               for field in VERSION_FIELDS)


def confirms_existing_edition(previous, incoming):
    # A shared release page can list more than one edition. The candidate
    # already passed the conflict check, so look for corroborating fields.
    return (any(previous.get(field) and incoming[field] for field in ("edition", "identifier"))
            and all(not previous.get(field) or incoming[field] for field in VERSION_FIELDS))


def shares_anchor(previous, incoming):
    return (bool(incoming["source"] and incoming["source"] == previous["source"])
            or same_file(incoming["file"], previous["file"]))


def same_title(previous, incoming):
    return normalized(incoming["title"]) in {
        normalized(name) for name in [previous["title"], *previous["aliases"]]
    }


def plausible_match(previous, incoming):
    if normalized(previous["location"]) != normalized(incoming["location"]):
        return False
    return not (previous.get("pdf_pages") and incoming.get("pdf_pages")
                and previous["pdf_pages"] != incoming["pdf_pages"])


def result_row(row):
    info = json.loads(row["metadata"])
    if info.get("source"):
        try:
            source_url(info["source"])
        except ValueError:
            info["source"] = ""
            info["source_hidden"] = True
    info["id"] = row["id"]
    info["updated_at_utc"] = row["updated_at"]
    if info["file"]:
        info["file_available"] = Path(info["file"]).is_file()
    return info


def validate_pdf_attachment(file, span):
    try:
        with open_pdf(file) as document:
            first, last = span if span is not None else (1, document.page_count)
            if not 1 <= first <= last <= document.page_count:
                raise ValueError(f"PDF page range {first}–{last} exceeds the valid range 1–{document.page_count}")
            for number in {first, last}:
                document.load_page(number - 1)
            return "readable_pdf"
    except PDFCheckError as error:
        if error.status == "parser_unavailable" and span is None:
            with open(file, "rb") as stream:
                if b"%PDF-" not in stream.read(1024):
                    raise PDFCheckError("not_pdf", "The file has no PDF header") from error
            return error.status
        raise


def pdf_digest(file):
    digest = hashlib.sha256()
    with open(file, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def add_entry(catalog, info, entry_id=None):
    info = dict(info)
    if info["source"]:
        info["source"] = source_url(info["source"])
    supplied_source = info["source"]
    requested_pages = info.get("pdf_pages")
    supplied_file = info["file"]
    with closing(sqlite3.connect(catalog, timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        if entry_id is not None:
            old = db.execute("SELECT * FROM editions WHERE id = ?", (entry_id,)).fetchone()
            if old is None:
                raise ValueError(f"No catalog record with ID {entry_id}")
            previous = json.loads(old["metadata"])
            if conflicting_version(previous, info):
                field_names = ", ".join(field for field in VERSION_FIELDS
                                        if previous.get(field) and info[field]
                                        and normalized(previous[field]) != normalized(info[field]))
                raise ValueError(f"Conflicting version fields ({field_names}). Add a separate record for a different edition")
        else:
            candidates = []
            for row in db.execute("SELECT * FROM editions"):
                existing = json.loads(row["metadata"])
                if (shares_anchor(existing, info) and same_title(existing, info)
                        and plausible_match(existing, info) and not conflicting_version(existing, info)):
                    candidates.append((row, existing))
            if len(candidates) > 1:
                ids = ", ".join(str(row["id"]) for row, _ in candidates)
                raise ValueError(f"Several records match (IDs {ids}). Supply version details or use --id")
            old, previous = candidates[0] if candidates else (None, {})
            if (old is not None and previous["file"] and info["file"]
                    and not same_file(previous["file"], info["file"])):
                raise ValueError(f"Different local file for record {old['id']}. Verify the edition and use --id, or supply distinct version details")
            if (old is not None and previous["file"] and not info["file"]
                    and any(info[field] and not previous.get(field) for field in VERSION_FIELDS)):
                raise ValueError(f"Record {old['id']} has a local file with unverified version details. "
                                 "Use --id after checking the file or supply the verified file path")
            if (old is not None and info["file"] and not previous["file"]
                    and not confirms_existing_edition(previous, info)):
                raise ValueError(f"Cannot confirm the file matches record {old['id']} from a shared source. "
                                 "Supply the verified edition details or attach the checked file with --id")
        if old:
            names = [*previous["aliases"], *info["aliases"], previous["title"]]
            for field in FIELDS:
                info[field] = info[field] or previous.get(field, "")
            # Do not silently carry a sensitive legacy URL into an update.
            if info["source"] and not supplied_source:
                source_url(info["source"])
            info["aliases"] = list(dict.fromkeys(name for name in names if name != info["title"]))
            # Old page coordinates describe the previous file only.
            if "pdf_pages" not in info and previous.get("pdf_pages") and same_file(info["file"], previous["file"]):
                info["pdf_pages"] = previous["pdf_pages"]
                if previous.get("pdf_pages_sha256"):
                    info["pdf_pages_sha256"] = previous["pdf_pages_sha256"]
            if same_file(info["file"], previous["file"]) and previous.get("pdf_check"):
                info["pdf_check"] = previous["pdf_check"]
        is_pdf_path = Path(info["file"]).suffix.lower() == ".pdf"
        if requested_pages is not None and not is_pdf_path:
            raise ValueError("--pages requires an associated local PDF")
        if is_pdf_path and (supplied_file or requested_pages is not None):
            span = info.get("pdf_pages")
            # Only an explicitly supplied range can be verified against new bytes.
            digest = pdf_digest(info["file"]) if requested_pages is not None else None
            info["pdf_check"] = validate_pdf_attachment(info["file"], requested_pages)
            if digest is not None:
                info["pdf_pages_sha256"] = digest
        search_text = "\x1f".join(compact(value) for value in [
            *(info[field] for field in FIELDS), *info["aliases"],
        ])
        metadata = json.dumps(info, ensure_ascii=False)
        if old is None:
            # Older catalogs derive this unique column from source URLs. Keep it
            # opaque for new records so updates can retain their integer IDs.
            record_id = db.execute(
                "INSERT INTO editions (identity, metadata, search_text) VALUES (lower(hex(randomblob(16))), ?, ?)",
                (metadata, search_text),
            ).lastrowid
        else:
            record_id = old["id"]
            db.execute(
                "UPDATE editions SET metadata = ?, search_text = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE id = ? AND metadata != ?",
                (metadata, search_text, record_id, metadata),
            )
        return result_row(db.execute("SELECT * FROM editions WHERE id = ?", (record_id,)).fetchone())


def cue_words(text):
    text = normalized(text).replace("’", "'").replace("‘", "'").replace("ʼ", "'")
    return " ".join("".join(
        char if unicodedata.category(char)[0] in "LMN" or char in "'+" else " "
        for char in text
    ).split())


def metadata_rank(entry, query):
    needle = cue_words(query)
    names = [cue_words(name) for name in [entry["title"], *entry["aliases"]]]
    if needle in names:
        return 0, "exact_title"
    if any(f" {needle} " in f" {name} " for name in names):
        return 1, "title_words"
    fields = [cue_words(entry.get(field, "")) for field in FIELDS]
    if all(any(f" {term} " in f" {name} " for name in names + fields) for term in needle.split()):
        return 2, "metadata_words"
    return 3, "normalized_metadata"


def search_entries(catalog, query, limit=None, *, entry_id=None):
    if not catalog.exists():
        return []
    terms = list(dict.fromkeys(compact(word) for word in query.split()))
    terms = [term for term in terms if term]
    if query.strip() and not terms:
        raise ValueError("Search requires letters or digits")
    if len(terms) > 50:
        raise ValueError("Use at most 50 distinct search terms")
    conditions = ["instr(search_text, ?) > 0" for _ in terms]
    params = list(terms)
    if entry_id is not None:
        conditions.append("id = ?")
        params.append(entry_id)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    with closing(sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT * FROM editions" + where + " ORDER BY updated_at DESC, id DESC",
            params,
        )
        entries = [result_row(row) for row in rows]
    if terms:
        ranked = []
        for entry in entries:
            rank, entry["metadata_match"] = metadata_rank(entry, query)
            ranked.append((rank, entry))
        ranked.sort(key=lambda item: item[0])
        entries = [entry for _, entry in ranked]
    return entries[:limit]


def uses_latin_words(query):
    letters = [char for char in unicodedata.normalize("NFKC", query) if char.isalpha()]
    return bool(letters) and all(unicodedata.name(char, "").startswith("LATIN ") for char in letters)


def page_excerpt(text, needle, latin_words=False, *, numeric=False):
    if numeric:
        return next((line.strip() for line in text.splitlines()
                     if needle in NUMBER_TOKEN.findall(normalized(line))), None)
    normalize_line = cue_words if latin_words else compact
    lines = [(line.strip(), normalize_line(line)) for line in text.splitlines()]
    lines = [(line, normalized) for line, normalized in lines if normalized]
    separator = " " if latin_words else ""
    offsets = list(accumulate(len(normalized) + len(separator) for _, normalized in lines))
    haystack = separator.join(normalized for _, normalized in lines)
    # The extra space on each side enforces full-word matching. Its offset is
    # canceled by the leading space in the wrapped needle.
    start = (f" {haystack} ".find(f" {needle} ") if latin_words else haystack.find(needle))
    if start < 0:
        return None
    first = bisect_right(offsets, start)
    last = bisect_right(offsets, start + len(needle) - 1)
    return "\n".join(line for line, _ in lines[first:last + 1])


def search_passages(catalog, query, within, limit, ocr=False, force_ocr=False, *, entry_id=None):
    if not compact(query):
        raise ValueError("Passage search requires letters or digits")
    latin_words = uses_latin_words(query)
    number = normalized(query)
    numeric = bool(NUMBER_TOKEN.fullmatch(number))
    needle = number if numeric else cue_words(query) if latin_words else compact(query)
    entries = search_entries(catalog, within, entry_id=entry_id)
    if entry_id is not None and not entries:
        raise ValueError(f"No catalog record with ID {entry_id}")
    hits = []
    notices = []
    result = {
        "catalog": str(catalog), "matches": hits, "notices": notices,
        "selected_editions": len(entries), "pages_checked": 0, "stopped_at_limit": False,
        "pages_ocr_attempted": 0, "files_checked": 0,
    }
    if not entries:
        return result
    try:
        import pymupdf
    except ImportError as error:
        raise ValueError("PDF passage search requires PyMuPDF; metadata search works without it") from error
    if ocr or force_ocr:
        from tibetan_ocr import has_tibetan_letters, read_scan_page, require_model

        require_model()

    files = defaultdict(list)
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
        files[os.path.normcase(str(file))].append(entry)

    for file_entries in files.values():
        file = Path(file_entries[0]["file"])
        empty_pages = []
        no_tibetan_pages = []
        file_info = {"file": str(file), "entry_ids": [entry["id"] for entry in file_entries]}
        if len(file_entries) == 1:
            file_info["entry"] = file_entries[0]
        result["files_checked"] += 1
        try:
            with pymupdf.open(file) as document:
                if not document.is_pdf or document.needs_pass:
                    notices.append({**file_info, "status": "not_pdf_or_locked"})
                    continue
                ranges = {}
                unscoped = []
                digest = (pdf_digest(file) if any(entry.get("pdf_pages_sha256")
                                                   for entry in file_entries) else None)
                for entry in file_entries:
                    span = entry.get("pdf_pages")
                    if span is None:
                        unscoped.append(entry)
                    elif not 1 <= span[0] <= span[1] <= len(document):
                        notices.append({"entry": entry, "status": "page_range_out_of_bounds",
                                        "pdf_page_count": len(document)})
                    elif not entry.get("pdf_pages_sha256") or entry["pdf_pages_sha256"] != digest:
                        status = "pdf_changed" if entry.get("pdf_pages_sha256") else "legacy_page_range_unverified"
                        notices.append({"entry": entry, "status": status})
                        unscoped.append(entry)
                    else:
                        ranges[entry["id"]] = span
                metadata = document.metadata or {}
                known_ocr = "uncorrected Tibetan OCR" in (metadata.get("keywords") or "")
                for index in range(1, len(document) + 1):
                    owners = [entry for entry in file_entries if entry["id"] in ranges
                              and ranges[entry["id"]][0] <= index <= ranges[entry["id"]][1]]
                    if not owners and not unscoped:
                        continue
                    page = document[index - 1]
                    result["pages_checked"] += 1
                    text = page.get_text()
                    excerpt = page_excerpt(text, needle, latin_words, numeric=numeric)
                    used_ocr = False
                    if excerpt is None and (force_ocr or (ocr and not has_tibetan_letters(text))):
                        result["pages_ocr_attempted"] += 1
                        try:
                            recognized = read_scan_page(page)
                        except (OSError, RuntimeError, ValueError, pymupdf.FileDataError) as error:
                            notices.append({
                                **file_info, "status": "ocr_failed", "pdf_page": index,
                                "detail": str(error),
                            })
                            recognized = ""
                        if recognized:
                            text = recognized
                            used_ocr = True
                            excerpt = page_excerpt(text, needle, latin_words, numeric=numeric)
                        elif compact(text):
                            no_tibetan_pages.append(index)
                    if not compact(text):
                        empty_pages.append(index)
                        continue
                    if excerpt is not None:
                        hit = {
                            "file": str(file),
                            "scope": "recorded_page_range" if owners else "file_only",
                            "entries": owners,
                            "unscoped_entry_ids": [entry["id"] for entry in unscoped],
                            "pdf_page": index,
                            "pdf_label": page.get_label() or None,
                            "known_ocr": known_ocr or used_ocr,
                            "excerpt": excerpt,
                        }
                        if len(owners) == 1:
                            hit["entry"] = owners[0]
                        hits.append(hit)
                    if len(hits) == limit:
                        result["stopped_at_limit"] = True
                        break
        except (OSError, RuntimeError, pymupdf.FileDataError) as error:
            notices.append({**file_info, "status": "could_not_read_pdf", "detail": str(error)})
        if empty_pages:
            notices.append({**file_info, "status": "pages_without_text", "pdf_pages": empty_pages})
        if no_tibetan_pages:
            notices.append({**file_info, "status": "no_tibetan_detected", "pdf_pages": no_tibetan_pages})
        if result["stopped_at_limit"]:
            break
    return result


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__ + " 管理本地文献索引。")
    parser.add_argument("--catalog", type=Path, help="local SQLite index path / 本地 SQLite 索引路径")
    parser.add_argument("--collection", choices=("dharma", "pdf"), default="dharma",
                        help="default catalog to use when --catalog is absent / 未指定 --catalog 时使用的索引")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add or update a specific edition / 添加或更新版本记录")
    for field in FIELDS:
        add.add_argument(f"--{field}")
    add.add_argument("--alias", action="append", default=[], help="alternate title, repeat as needed / 异名，可重复")
    add.add_argument("--id", type=int, help="update the verified record with this ID / 按 ID 更新已核实的记录")
    add.add_argument("--pages", type=int, nargs=2, metavar=("FIRST", "LAST"),
                     help="inclusive PDF reader page numbers for the recorded passage / 篇章在 PDF 阅读器中的起止页，含首尾")
    search = commands.add_parser("search", help="look up previously saved editions / 查已收藏的版本")
    search.add_argument("query", nargs="?", default="", help="search terms / 检索词")
    search.add_argument("--limit", type=int, default=30, help="result limit / 结果上限 (1–100)")
    passage = commands.add_parser("passage", help="find a phrase in saved local PDFs / 在已关联的本地 PDF 中找引句")
    passage.add_argument("phrase", help="text to find / 引句")
    scope = passage.add_mutually_exclusive_group()
    scope.add_argument("--within", default="", help="filter editions by their catalog metadata / 按书目字段筛选")
    scope.add_argument("--id", type=int, help="search the PDF associated with one exact catalog record / 只查该记录关联的 PDF")
    passage.add_argument("--limit", type=int, default=20, help="result limit / 结果上限 (1–100)")
    ocr_mode = passage.add_mutually_exclusive_group()
    ocr_mode.add_argument("--ocr", action="store_true", help="recognize Tibetan on pages lacking Tibetan text / 识别没有藏文文本的页面")
    ocr_mode.add_argument("--force-ocr", action="store_true",
                          help="recognize Tibetan on any selected page without a match / 对范围内尚未命中的页面识别藏文")
    args = parser.parse_args()
    default_catalog = PDF_CATALOG if args.collection == "pdf" else DEFAULT_CATALOG
    catalog = (args.catalog or default_catalog).expanduser().resolve()
    try:
        if args.command == "add":
            entry = entry_from_args(args)
            if args.catalog is None and args.id is None:
                catalog.parent.mkdir(parents=True, exist_ok=True)
            if args.id is not None and not catalog.is_file():
                raise ValueError(f"Catalog not found: {catalog}")
            result = {"catalog": str(catalog), "entry": add_entry(catalog, entry, args.id)}
        else:
            if not 1 <= args.limit <= 100:
                parser.error("--limit must be between 1 and 100")
            if args.command == "search":
                result = {"catalog": str(catalog), "entries": search_entries(catalog, args.query, args.limit)}
            else:
                result = search_passages(catalog, args.phrase, args.within, args.limit,
                                         ocr=args.ocr, force_ocr=args.force_ocr, entry_id=args.id)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(f"Catalog operation failed / 文献索引操作失败（{catalog}）：{error}")


if __name__ == "__main__":
    main()
