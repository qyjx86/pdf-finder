# Local collections

[简体中文](../library.md)

Use only when asked to catalog or retrieve an item. Run commands from the skill folder. Replace `py -3` with `python3` as appropriate. The default Dharma catalog is `Documents/Codex/dharma-library.sqlite3` under the home directory. For general documents put `--collection pdf` before the subcommand to select `pdf-library.sqlite3` in the same folder. An explicit `--catalog <path>` overrides the choice. The default directory is created on first save. Online searches and read-only lookups do not add records.

## Save an edition

Use a verified public source. Keep credentials, private shares and signed URLs out of command arguments and metadata. If only a temporary link exists, find a permanent publication page or register a saved file alone. Common token and signature parameters are rejected. Legacy URLs matching these checks are hidden in results with `source_hidden`. The database and backups are not automatically scrubbed. Use `add --id <ID> --source "<verified public page>"` to replace a hidden source when updating.

Create a record per selected translation, edition or printing with a title and either a verified source or existing file. Preserve volume, pages, part ID, credits and verified aliases. The catalog does not move PDFs or automatically scan folders.

```powershell
py -3 scripts/library.py add --title "Mahāmudrā Aspiration Prayer" --author "Third Karmapa, Rangjung Dorje" --tradition "Karma Kagyu" --edition "Collected Works, 2013" --language "Tibetan" --location "Vol. 20, pp. 627–632, MW3PD1288_8FBDC4" --source "https://iiifpres.bdrc.io/wv:bdr:MW3PD1288_8FBDC4::bdr:I4PD38/manifest" --alias "了义大手印祈愿文" --alias "nges don phyag rgya chen po'i smon lam"
```

Add `--file "<existing path>"` to attach a file. PyMuPDF checks type, password protection, parsing and sampled pages before a PDF is attached or replaced. Failed checks leave existing records unchanged. Without the parser only the header is checked and `pdf_check: parser_unavailable` means the content is unverified. Source-only entries and other ebook formats remain available.

For a collection, record each verified inclusive viewer range with `--pages FIRST LAST`, counting from one. This requires PyMuPDF. Put printed locations and part IDs in `--location`. Use `--kind`, `--identifier`, `--translator` and repeatable `--alias` as appropriate.

Records can merge when source or file, title, location and version fields agree. For a shared source provide a verified edition or identifier and all known author, translator, language and lineage fields. When unsure or facing multiple candidates, inspect the title page before using `add --id <ID> --file "<verified file>"`. Keep differing authors, lineages and editions separate. To add just a source, use `add --id 3 --source "<verified URL>"`. Legacy records remain readable. The most recent attachment check is in `pdf_check`.

## Find a record

```powershell
py -3 scripts/library.py search "Kagyu Mahāmudrā"
py -3 scripts/library.py search "nges don"
py -3 scripts/library.py --collection pdf search "Python"
```

Each space-separated term must occur in the saved metadata. Try title, alias, author, lineage, location, edition, variant script or Wylie. Enter no terms for recent records. Report the recorded edition and, if the file moved, a usable public source if available. Prefer `exact_title` or `title_words`. Check Wylie punctuation and syllables against original titles for broader `normalized_metadata` matches.

## Find a passage

Use PyMuPDF with `passage` on associated local PDFs. Filter on title, aliases, author or lineage with `--within`. For a specific edition use `search` first and then `passage "<quote>" --id <ID>`. Latin word boundaries and numeric boundaries including decimal points are preserved. Chinese and Tibetan can span lines.

```powershell
py -3 scripts/library.py passage "ངེས་དོན་ཕྱག་རྒྱ་ཆེན་པོའི་སྨོན་ལམ" --within "Mahāmudrā"
```

Report excerpts, one-based viewer pages, available labels and actual coverage. Each file page appears once. For `recorded_page_range`, the file digest matches and the hit falls within the ranges of the listed `entries`. For `pdf_changed` or `legacy_page_range_unverified`, attribute to the file only until checked. Re-register with `add --id <ID> --pages FIRST LAST` after verification or supply a new range alongside a replacement.

For `file_only`, inspect the page and printed pagination before attributing the hit to any of the `unscoped_entry_ids`. Mention inaccessible files, image-only pages and source-only records. When no match is found, report files and pages checked. Split a cross-page quote into two searches. The default result limit is 20 pages, adjustable with `--limit`.

## Tibetan scans

For requested scan searches use `--ocr` to recognize pages lacking Tibetan letters with the bundled local model after checking existing text. Use `--force-ocr` on unmatched pages if headers or poor OCR obscure the scan. Narrow with `--within` or `--id`. Neither search writes to the catalog or file. Report pages read and OCR attempts, and check quotations against the original.

```powershell
py -3 scripts/library.py passage "ངེས་དོན་" --within "Mahāmudrā" --ocr
```
