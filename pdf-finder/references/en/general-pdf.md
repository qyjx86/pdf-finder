# Finding and checking PDFs

[简体中文](../general-pdf.md)

Track reply and document languages separately. Keep edition and translator requirements when searching in other languages. A request to switch the reply language leaves all document requirements intact.

## Start with the available clues

| Request | First search | Verification |
| --- | --- | --- |
| Specific item | Combine the title with the author, publisher or full identifier. Keep leading zeros, suffixes, years and revisions. | Compare the original with the publication record. If title and identifier disagree, investigate each and report the conflict. |
| A topic | Add purpose, level and file type. Try original-language terms and simplified or traditional Chinese where relevant. For example, combine “sound synthesis” with “lecture notes”. | Read the contents or a relevant section and explain how each item helps. Count one copy per edition. Respect the requested number and report shortfalls. |
| Quotation, screenshot or cover | Extract distinctive phrases, headings, figure captions, imprints and marks. Try exact text, joined lines, variant scripts and likely OCR errors. | Check the source page and context against the image. Follow footnotes to the original. If only a quotation is visible, leave the earliest source open. |
| Chapter, issue, table or attachment | Start from the parent volume, syllabus, journal issue, announcement or policy. | Check page limits, attachment numbers and table headings. Give viewer and printed pages when available, or a section name. |
| Compare editions | Cross-check original titles, author variants, identifiers and historical catalogs. | Merge mirrors of the same edition. Keep translations, revisions and publication stages separate. List gaps. |
| Mixed list | Retain each number and its constraints. Reuse checks for duplicates. | Account for each entry. Distinguish inaccessible, searched without success and still unchecked. |

## Choose sources

The best identification record and the most readable copy can come from different sites. Follow general search results back to publishers. Try `"title" filetype:pdf` and `site:publisher.example title`. Also try without a format filter to find generated downloads, volumes and URLs without extensions.

| Material | Where to look | Details to check |
| --- | --- | --- |
| Books and textbooks | Publishers, authors, national libraries, WorldCat, open textbook collections, DOAB, Project Gutenberg | Author, translator, edition, year, volume and format-specific ISBN. Check modern translations separately from public-domain originals. |
| Lecture notes, tutorials and exercises | Departments, instructors, open courses and reading lists | Course number, instructor, term and lecture. Distinguish slides, assignments, answers and complete notes. |
| Papers, theses and proceedings | DOI, journal, conference, degree-granting institution, repositories, arXiv, PubMed Central | Title, author, issue, degree, corrections, withdrawals and publication stage. |
| Manuals, software documentation and data sheets | Manufacturer support, version archives, product pages | Suffix, region, language, hardware, firmware and software version. Separate full manuals from quick starts and supplements. |
| Reports and statistics | Issuers, statistical agencies, exchanges, research institutes | Entity, reporting period, issue, release date and revision. Distinguish reports from abstracts and promotional material. |
| Standards, policies and forms | Standards bodies, gazettes, agencies and attachments | Jurisdiction, full number, publication and effective dates, replacements, withdrawals and attachment numbers. For the current version, give official status and date checked. |
| Periodicals and archives | Publisher, digital library, local archive | Year, issue, folio, reference number, volume and gaps. Separate scan numbers from printed pages. |
| Exhibition catalogs, scores and other material | Museums, organizers, creators, collecting institutions | Exhibition, editor, work number, instrumentation and full score versus individual parts. |

Use other languages to confirm identity while preserving requested document languages. For “third edition, PDF preferred”, a verified web copy of that edition is an option. For “only the complete third edition in PDF”, report a gap if the file is missing. Offer other editions as substitutes only with permission.

### Finding a paper

Look up a title, DOI, author or distinctive reference on the publication page. Use [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) to resolve ambiguous metadata. If access is limited, try the institutional repository, author, proceedings or [Unpaywall](https://unpaywall.org/products/extension). Open the candidate and identify the published version, accepted manuscript or preprint. If the requested published version is missing, say so. For explicit requests for paper PDFs by topic, return titles, venues, versions and access links.

## Verification and ranking

1. Compare the title page, cover, copyright page, identifiers and record. Give one distinguishing fact. Filenames, snippets and automatic PDF titles are clues.
2. Read the requested body text. For full works inspect contents, opening and closing chapters and volume continuity. Check suspect gaps. State the positions sampled. Test a phrase for searchable copies and flag image-only pages.
3. Label actual access. Distinguish opened PDFs, download pages, web text, previews, catalog records, login, payment, expired links and tool limitations. Name HTML or EPUB accurately. Prefer a stable source for temporary downloads. Retry via the institution or an authorized alternative. Offer public author copies, library loans or publisher options where access is restricted.
4. Among equivalent matches, prefer verified PDFs, then official download pages, then allowed web or scan alternatives. Merge mirrors, retaining useful image and text variants. Stop at the requested count or report sources checked and gaps when candidates repeat.
5. Lead with the best source and edition evidence. For lists keep the original order, status, coverage and any access conditions beside each link.

### Saving on request

Download to a temporary path. Check format, page count, title page and relevant text before saving without overwriting an existing file. From the skill directory, run `python scripts/pdf_check.py "file.pdf"`, optionally repeating `--page 36` for individual pages, or use another reader. For `repaired_pdf` try the original host again. Report locked files, login pages, parser failures, repaired copies and unverified candidates. Check edition and completeness separately. Give the saved path and stable source. Catalog only on request.
