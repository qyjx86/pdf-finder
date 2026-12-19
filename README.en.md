<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.svg">
  <img alt="PDF Finder" src="docs/cover.svg" width="1600">
</picture>

[简体中文](README.md) · **English**　｜　[Download PDF Finder 1.0.0](https://github.com/qyjx86/pdf-finder/releases/latest) · [Examples](#three-real-searches) · [License](LICENSE)

# PDF Finder

Find PDFs, ebooks, and Tibetan Buddhist texts in Codex. **PDF Finder follows search results to the original document, checks the edition you asked for, and tells you which pages it could verify.**

Start with a title, topic, screenshot, quotation, model number, DOI, or reading list. If only a preview, web edition, or library loan is available, the result explains the limitation. You can ask for a specific paper in PDF form. Use a regular chat for paper recommendations and literature reviews.

Coverage depends on available search services and source access. Some documents may be unavailable. For Buddhist texts with explicit distribution restrictions, the skill provides public catalog records and official access instructions only.

## Quick start

1. Download **`pdf-finder.zip`** from the [latest release](https://github.com/qyjx86/pdf-finder/releases/latest) and unzip it. Choose `dharma-finder.zip` only if you already use the older `$dharma-finder` command and want to keep it. Install one package.
2. Move the folder containing `SKILL.md` into `%USERPROFILE%\.agents\skills\` on Windows or `~/.agents/skills/` on macOS and Linux. For the default package, the path should end in `skills/pdf-finder/SKILL.md`.
3. Open a new Codex chat with web access and try this request.

```text
Use $pdf-finder to find the first English edition of Think DSP published by Allen B. Downey. Link to the original PDF and tell me which sections you checked.
```

**How strict is the file requirement?** Ask for “the third edition, PDF preferred” to allow an online copy of that edition. Ask for “only the complete third edition as a PDF” to exclude web editions from the results.

## Three real searches

These examples report what was checked at the time of each search. Publishers may update the files. Page counts refer to the PDF viewer.

### Textbook · Which edition did the author publish?

> Find the first English edition of Think DSP as a PDF from the author.

[Green Tea Press PDF](https://greenteapress.com/thinkdsp/thinkdsp.pdf) · 153 pages. The title page credits Allen B. Downey and identifies version 1.1.6. Spot checks covered the opening of chapter 1 and the end of chapter 11.

### Camera manual · Does the model match?

> Find Sony’s Simplified Chinese help guide for the ILCE-7M4. I need the supplied accessories list and troubleshooting instructions.

[Sony help guide](https://helpguide.sony.net/ilc/2110/v1/zh-cn/print.pdf) · 553 pages. The opening page identifies the ILCE-7M4 (α7 IV). Checks covered the accessories list and troubleshooting on the final page.

### Tibetan Buddhist texts · Checking a translation against the Tibetan text

> Find Khenpo Sodargye’s Chinese translation of The Thirty-Seven Practices of Bodhisattvas so I can read it alongside the Tibetan text.

Lotsawa House provides separate pages for the [Chinese translation](https://www.lotsawahouse.org/zh/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas) and the [Tibetan text](https://www.lotsawahouse.org/bo/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas). Checks covered the translator credit and verse 37 in Chinese and the colophon in Tibetan. Both pages list a PDF option. This search verified the web texts only.

## Optional tools

| Task | Requirements |
| --- | --- |
| Find public documents and check editions | Web access in Codex. [Exa](pdf-finder/references/exa.md) is optional for broader or multilingual searches. |
| Manage your [local catalog](pdf-finder/references/library.md) or [locate a text in a BDRC volume](pdf-finder/references/bdrc.md) | Python 3.9 or later. |
| Use the bundled scripts to inspect PDFs, search local text, export scans, or run Tibetan OCR | Install [PyMuPDF](https://pypi.org/project/PyMuPDF/) in your virtual environment with `python -m pip install pymupdf`. |

Local Windows tests used Python 3.14 and [PyMuPDF 2.1](https://pypi.org/project/PyMuPDF/2.1/), which requires Python 3.11 or later. On macOS and Linux, replace `py -3` in the examples with the appropriate `python3` command. Use OCR to locate passages and check quotations against the scans.

## Local collections and privacy

Ask to “search only my collection” to restrict the scripts to local catalogs and files. If you allow a follow-up web search, the skill directs Codex to send only the necessary public details, such as title, author, or model number.

PDF Finder adds a record only when you ask it to. Catalogs store titles, sources, local paths, and verified page ranges under `Documents/Codex` in your home directory. Both commands use `pdf-library.sqlite3` for general documents and `dharma-library.sqlite3` for Buddhist texts. To clear a catalog, back up and remove its database file. PDFs are stored separately.

Save stable, public landing pages. The catalog rejects common token and signature parameters and hides matching links in older results. These checks cannot identify every private URL and leave existing databases intact. Remove private titles, local paths, and access credentials before posting an issue.

[Report an installation issue, a missed document, or a wrong edition](https://github.com/qyjx86/pdf-finder/issues/new/choose). Use a public example and describe what you expected and what happened.

## Documentation and testing

The detailed guides are in Chinese. [Skill instructions](pdf-finder/SKILL.md) · [General search](pdf-finder/references/general-pdf.md) · [Tibetan Buddhist texts](pdf-finder/references/dharma.md) · [Interactive demo](docs/通用PDF检索设计方案.html) (download and open in a browser) · [Live search scenarios](tests/search-cases.md)

Run `python -m unittest discover -s tests -v` from the repository root. PDF-dependent tests are skipped if PyMuPDF is missing. Run `python tools/package.py dist` to build both archives. Update `RELEASE_FILES` in the packaging script when adding files to the distribution.

## License

The original code, skill instructions, and documentation are licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE). [Bundled third-party assets](pdf-finder/assets/THIRD_PARTY.md) and the separately installed [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) retain their own licenses.
