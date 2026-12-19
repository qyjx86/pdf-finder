import hashlib
from contextlib import closing
import json
import posixpath
import re
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

SCRIPTS = Path(__file__).resolve().parents[1] / "pdf-finder/scripts"
sys.path.insert(0, str(SCRIPTS))
import bdrc_pages
import library
import pdf_check

try:
    import pymupdf
except ImportError:
    pymupdf = None


def record(title, **fields):
    result = dict.fromkeys(library.FIELDS, "")
    result.update(title=title, aliases=[], **fields)
    return result


def make_pdf(path, pages=1, **save_options):
    with pymupdf.open() as document:
        for _ in range(pages):
            document.new_page()
        document.save(path, **save_options)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.catalog = self.folder / "library.sqlite3"

    def test_private_links_rejected_without_echo_or_write(self):
        for suffix in ("?token=sample-only", "?X-Amz-Signature=sample-only",
                       "#access_token=sample-only", "?auth%4Bey=sample-only",
                       "?next=https%3A%2F%2Fexample.org%2F%3Fsig%3Dsample-only",
                       "?key=sample-only", "#/download?api_key=sample-only"):
            with self.subTest(suffix=suffix):
                url = "https://example.org/book" + suffix
                with self.assertRaisesRegex(ValueError, "stable public"):
                    library.add_entry(self.catalog, record("Book", source=url))
                self.assertFalse(self.catalog.exists())
        for url in ("https://example.org/?token=sample-only", "https://user:sample-only@example.org"):
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "library.py"), "--catalog", str(self.catalog),
                 "add", "--title", "Book", "--source", url], capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(b"sample-only", result.stdout + result.stderr)
            self.assertFalse(self.catalog.exists())

    def test_public_source_parameters_preserved_on_failed_update(self):
        url = "https://example.org/entry?id=00083&lang=zh#page=36"
        saved = library.add_entry(self.catalog, record("Book", source=url))
        self.assertEqual(saved["source"], url)
        before = self.catalog.read_bytes()
        with self.assertRaises(ValueError):
            library.add_entry(self.catalog, record("", source=url + "&sig=example"), saved["id"])
        self.assertEqual(before, self.catalog.read_bytes())

    def test_private_legacy_source_hidden_until_replaced(self):
        old = record("Book", source="https://example.org/book?access_token=sample-only")
        with closing(sqlite3.connect(self.catalog)) as db, db:
            db.execute(library.SCHEMA)
            db.execute("INSERT INTO editions (identity, metadata, search_text) VALUES (?, ?, ?)",
                       ("legacy", json.dumps(old), "book"))
        before = self.catalog.read_bytes()
        hit, = library.search_entries(self.catalog, "Book")
        self.assertEqual(hit["source"], "")
        self.assertTrue(hit["source_hidden"])
        self.assertNotIn("sample-only", json.dumps(hit))
        with self.assertRaisesRegex(ValueError, "stable public"):
            library.add_entry(self.catalog, record("", author="A"), hit["id"])
        self.assertEqual(before, self.catalog.read_bytes())
        new = library.add_entry(self.catalog, record("", source="https://example.org/book"), hit["id"])
        self.assertEqual(new["source"], "https://example.org/book")
        self.assertNotIn("source_hidden", new)

    def test_shared_url_and_conflicting_translations(self):
        url = "https://example.org/books"
        first = library.add_entry(self.catalog, record(
            "Test", source=url, edition="A", language="English"))
        second = library.add_entry(self.catalog, record("Test", source=url, edition="B", language="Chinese"))
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(second["file"], "")
        self.assertEqual(len(library.search_entries(self.catalog, "Test")), 2)
        with self.assertRaisesRegex(ValueError, "Several records"):
            library.add_entry(self.catalog, record("Test", source=url))

    def test_legacy_row_and_source_added_by_id(self):
        path = str(self.folder / "a.pdf")
        old = {field: "" for field in ("title", "author", "tradition", "edition", "language", "location", "source", "file")}
        old.update(title="Test", file=path, aliases=[])
        with closing(sqlite3.connect(self.catalog)) as db, db:
            db.execute(library.SCHEMA)
            db.execute("INSERT INTO editions (id, identity, metadata, search_text) VALUES (?, ?, ?, ?)",
                       (23, json.dumps(["file", path, ""]), json.dumps(old), "test"))
        self.assertEqual(library.search_entries(self.catalog, "test")[0]["id"], 23)
        saved = library.add_entry(self.catalog, record("", source="https://example.org/book"), entry_id=23)
        self.assertEqual(saved["id"], 23)
        self.assertEqual(saved["file"], path)
        self.assertEqual(saved["title"], "Test")
        self.assertEqual(len(library.search_entries(self.catalog, "")), 1)

    def test_only_verified_metadata_updates_a_file(self):
        url = "https://example.org/book"
        path = self.folder / "a.epub"
        path.touch()
        saved = library.add_entry(self.catalog, record("Test", source=url, file=str(path)))
        with self.assertRaisesRegex(ValueError, "unverified version"):
            library.add_entry(self.catalog, record("Test", source=url, language="Chinese"))
        fresh = library.search_entries(self.catalog, "")[0]
        self.assertEqual((fresh["id"], fresh["language"]), (saved["id"], ""))

    def test_ambiguous_file_cannot_attach_to_source_only_edition(self):
        url = "https://example.org/shared-page"
        file = str(self.folder / "edition-b.pdf")
        first = library.add_entry(self.catalog, record("Test", source=url, edition="A", language="English"))
        for details in ({}, {"edition": "A"}):
            with self.subTest(details=details), self.assertRaisesRegex(ValueError, "Cannot confirm the file"):
                library.add_entry(self.catalog, record("Test", source=url, file=file, **details))
        self.assertEqual(library.search_entries(self.catalog, "")[0]["file"], "")
        matching_file = str(self.folder / "edition-a.pdf")
        if pymupdf is not None:
            make_pdf(matching_file)
            make_pdf(file)
        else:
            Path(matching_file).write_bytes(b"%PDF-1.7\n")
            Path(file).write_bytes(b"%PDF-1.7\n")
        saved = library.add_entry(self.catalog, record(
            "Test", source=url, file=matching_file, edition="A", language="English"))
        self.assertEqual((saved["id"], saved["file"]), (first["id"], matching_file))
        other = library.add_entry(self.catalog, record("Other", source=url))
        fresh = library.add_entry(self.catalog, record("", file=file), entry_id=other["id"])
        self.assertEqual((fresh["id"], fresh["file"]), (other["id"], file))

    def test_exact_wylie_precedes_punctuation_insensitive_match(self):
        exact = "gsung 'bum 'a pa'i dkar chag"
        approximate = "gsung 'bum a pa'i dkar chag"
        for index, name in enumerate([exact, approximate]):
            library.add_entry(self.catalog, record(name, source=f"https://example.org/{index}"))
        hits = library.search_entries(self.catalog, exact)
        self.assertEqual([(row["title"], row["metadata_match"]) for row in hits],
                         [(exact, "exact_title"), (approximate, "normalized_metadata")])

    def test_shared_source_requires_known_author_and_keeps_traditions_separate(self):
        source = "https://example.org/collection"
        first = library.add_entry(self.catalog, record("Book", author="Alice", edition="3", source=source))
        with self.assertRaisesRegex(ValueError, "Cannot confirm the file"):
            library.add_entry(self.catalog, record("Book", edition="3", source=source,
                                                   file=str(self.folder / "bob.pdf")))
        with self.assertRaisesRegex(ValueError, "Conflicting version fields.*author"):
            library.add_entry(self.catalog, record("", author="Bob", file=str(self.folder / "bob.pdf")),
                              entry_id=first["id"])
        self.assertEqual(library.search_entries(self.catalog, "Book")[0]["author"], "Alice")
        first = library.add_entry(self.catalog, record("Prayer", tradition="Nyingma", source=source))
        second = library.add_entry(self.catalog, record("Prayer", tradition="Kagyu", source=source))
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual({entry["tradition"] for entry in library.search_entries(self.catalog, "Prayer")},
                         {"Nyingma", "Kagyu"})

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_replaced_pdf_and_legacy_coordinates_stay_unscoped(self):
        path = self.folder / "volume.pdf"
        original = self.folder / "new.pdf"
        for file, text in ((path, "Old paragraph"), (original, "New paragraph")):
            with pymupdf.open() as document:
                document.new_page().insert_text((20, 30), text)
                document.save(file)
        saved = library.add_entry(self.catalog, record("Old Chapter", file=str(path), pdf_pages=[1, 1]))
        original.replace(path)
        for expected in ("pdf_changed", "legacy_page_range_unverified"):
            if expected.startswith("legacy"):
                with closing(sqlite3.connect(self.catalog)) as db, db:
                    old = json.loads(db.execute("SELECT metadata FROM editions").fetchone()[0])
                    del old["pdf_pages_sha256"]
                    db.execute("UPDATE editions SET metadata=?", (json.dumps(old),))
            before = self.catalog.read_bytes()
            result = library.search_passages(self.catalog, "New paragraph", "", 20, entry_id=saved["id"])
            hit, = result["matches"]
            self.assertEqual(hit["scope"], "file_only")
            self.assertNotIn("entry", hit)
            self.assertEqual(result["notices"][0]["status"], expected)
            self.assertEqual(self.catalog.read_bytes(), before)
        library.add_entry(self.catalog, record("", pdf_pages=[1, 1]), entry_id=saved["id"])
        result = library.search_passages(self.catalog, "New paragraph", "", 20, entry_id=saved["id"])
        self.assertEqual(result["matches"][0]["scope"], "recorded_page_range")

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_exact_record_scope_and_number_matching(self):
        entries = {}
        for title, text in (("A2", "Section 11.2"), ("A20", "wiring, 2112"),
                            ("A2 Pro", "wiring, 112.")):
            path = self.folder / (title + ".pdf")
            with pymupdf.open() as document:
                document.new_page().insert_text((20, 30), text)
                document.save(path)
            entries[title] = library.add_entry(self.catalog, record(title, file=str(path), pdf_pages=[1, 1]))
        result = library.search_passages(self.catalog, "wiring", "", 20, entry_id=entries["A2"]["id"])
        self.assertEqual(result["selected_editions"], 1)
        self.assertEqual(result["matches"], [])
        result = library.search_passages(self.catalog, "112", "", 20)
        self.assertEqual([hit["entry"]["title"] for hit in result["matches"]], ["A2 Pro"])
        result = library.search_passages(self.catalog, "11.2", "", 20)
        self.assertEqual([hit["entry"]["title"] for hit in result["matches"]], ["A2"])

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_shared_file_scope_and_legacy_notes(self):
        path = self.folder / "volume.pdf"
        with pymupdf.open() as document:
            for content in ["Alpha", "Beta and the target phrase"]:
                document.new_page().insert_text((20, 30), content)
            document.save(path)
        for index, title in enumerate(["Alpha", "Beta"], start=1):
            library.add_entry(self.catalog, record(title, file=str(path), pdf_pages=[index, index]))
        result = library.search_passages(self.catalog, "target phrase", "Alpha", 20)
        self.assertEqual(result["pages_checked"], 1)
        self.assertEqual(result["matches"], [])
        result = library.search_passages(self.catalog, "target phrase", "", 20)
        self.assertEqual((result["files_checked"], result["pages_checked"]), (1, 2))
        hit, = result["matches"]
        self.assertEqual((hit["entry"]["title"], hit["pdf_page"], hit["scope"]),
                         ("Beta", 2, "recorded_page_range"))
        for title in ["Legacy1", "Legacy2"]:
            library.add_entry(self.catalog, record(title, file=str(path)))
        result = library.search_passages(self.catalog, "target phrase", "Legacy", 20)
        hit, = result["matches"]
        self.assertEqual(len(hit["unscoped_entry_ids"]), 2)
        self.assertEqual(hit["scope"], "file_only")
        result = library.search_passages(self.catalog, "target phrase", "Legacy1", 20)
        hit, = result["matches"]
        self.assertNotIn("entry", hit)
        self.assertEqual(hit["entries"], [])

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_invalid_span_cannot_replace_existing_range(self):
        path = self.folder / "volume.pdf"
        with pymupdf.open() as document:
            document.new_page()
            document.new_page()
            document.save(path)
        first = library.add_entry(self.catalog, record("Part", file=str(path), pdf_pages=[1, 2]))
        before = self.catalog.read_bytes()
        with self.assertRaisesRegex(ValueError, "valid range 1–2"):
            library.add_entry(self.catalog, record("", pdf_pages=[1, 200]), entry_id=first["id"])
        self.assertEqual(self.catalog.read_bytes(), before)
        self.assertEqual(library.search_entries(self.catalog, "")[0]["pdf_pages"], [1, 2])

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_login_page_cannot_be_attached_or_replace_an_existing_pdf(self):
        fake = self.folder / "login.pdf"
        fake.write_text("<html><body>Login required</body></html>", encoding="utf-8")
        source = "https://example.org/download"
        for span in ({}, {"pdf_pages": [1, 1]}):
            with self.subTest(span=span), self.assertRaises(pdf_check.PDFCheckError):
                library.add_entry(self.catalog, record("Fake", file=str(fake), **span))
        self.assertEqual(library.search_entries(self.catalog, ""), [])

        path = self.folder / "ok.pdf"
        make_pdf(path, pages=2)
        saved = library.add_entry(self.catalog, record("Book", file=str(path), pdf_pages=[1, 2]))
        self.assertEqual(saved["pdf_check"], "readable_pdf")
        with self.assertRaises(pdf_check.PDFCheckError):
            library.add_entry(self.catalog, record("", file=str(fake)), entry_id=saved["id"])
        book, = library.search_entries(self.catalog, "")
        self.assertEqual((book["file"], book["pdf_pages"]), (str(path), [1, 2]))
        self.assertEqual(library.add_entry(self.catalog, record("Link", source=source))["source"], source)

    def test_optional_parser_allows_unverified_attachment_without_page_range(self):
        path = self.folder / "local.pdf"
        path.write_bytes(b"%PDF-1.7\n")
        with patch.dict(sys.modules, {"pymupdf": None}):
            fake = self.folder / "login.pdf"
            fake.write_bytes(b"<html>Login required</html>")
            with self.assertRaisesRegex(pdf_check.PDFCheckError, "no PDF header"):
                library.add_entry(self.catalog, record("Login", file=str(fake)))
            saved = library.add_entry(self.catalog, record("Local", file=str(path)))
            self.assertEqual(saved["pdf_check"], "parser_unavailable")
            with self.assertRaisesRegex(pdf_check.PDFCheckError, "requires PyMuPDF"):
                library.add_entry(self.catalog, record("", pdf_pages=[1, 1]), entry_id=saved["id"])
        self.assertNotIn("pdf_pages", library.search_entries(self.catalog, "")[0])
        self.assertEqual(library.search_entries(self.catalog, "")[0]["pdf_check"], "parser_unavailable")

    def test_latin_passages_respect_word_boundaries(self):
        self.assertIsNone(library.page_excerpt("They drifted apart.", "a part", latin_words=True))
        self.assertIsNone(library.page_excerpt("They read the whole part.", "e part", latin_words=True))
        self.assertEqual(library.page_excerpt("Hello\nread a,\npart here.\nBye", "a part", latin_words=True),
                         "read a,\npart here.")
        self.assertEqual(library.page_excerpt("若执著此生，\n则非佛法行者。", "若执著此生则非佛法行者"),
                         "若执著此生，\n则非佛法行者。")

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_forced_ocr_checks_an_existing_text_layer_on_miss(self):
        path = self.folder / "scan.pdf"
        with pymupdf.open() as document:
            document.new_page().insert_text((20, 30), "Header")
            document.save(path)
        library.add_entry(self.catalog, record("Scan", file=str(path)))
        file_digest = hashlib.sha256(path.read_bytes()).digest()
        with patch("tibetan_ocr.has_tibetan_letters", return_value=True), patch(
            "tibetan_ocr.read_scan_page", return_value="OCR target"
        ), patch("tibetan_ocr.require_model"):
            quick = library.search_passages(self.catalog, "OCR target", "", 20, ocr=True)
            forced = library.search_passages(self.catalog, "OCR target", "", 20, force_ocr=True)
        self.assertEqual((quick["pages_ocr_attempted"], forced["pages_ocr_attempted"]), (0, 1))
        self.assertTrue(forced["matches"][0]["known_ocr"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), file_digest)


@unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
class PDFCheckTests(unittest.TestCase):
    def test_repaired_document_is_reported_separately(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "repaired.pdf"
            make_pdf(path)
            content = path.read_bytes()
            path.write_bytes(content[:content.index(b"xref")])
            result = pdf_check.inspect_pdf(path)
            self.assertEqual((result["status"], result["page_count"]), ("repaired_pdf", 1))
            with self.assertRaises(pdf_check.PDFCheckError) as error:
                library.validate_pdf_attachment(path, None)
            self.assertEqual(error.exception.status, "repaired_pdf")
    def test_scanned_locked_damaged_and_missing_files(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            scan = root / "scan.pdf"
            with pymupdf.open() as document:
                page = document.new_page()
                image = pymupdf.Pixmap(pymupdf.csGRAY, (0, 0, 20, 20), False)
                image.clear_with(127)
                page.insert_image(page.rect, pixmap=image)
                document.save(scan)
            result = pdf_check.inspect_pdf(scan)
            self.assertEqual(result["page_count"], 1)
            self.assertFalse(result["sampled_pages"][0]["has_extractable_text"])
            self.assertEqual(result["status"], "readable_pdf")
            locked = root / "locked.pdf"
            make_pdf(locked, encryption=pymupdf.PDF_ENCRYPT_AES_128, user_pw="test-password")
            damaged = root / "damaged.pdf"
            damaged.write_bytes(b"%PDF-1.7\n1 0 obj\n")
            for path, expected in ((locked, "locked"), (damaged, "invalid_pdf"),
                                   (root / "missing.pdf", "file_unavailable")):
                with self.subTest(path=path), self.assertRaises(pdf_check.PDFCheckError) as error:
                    pdf_check.inspect_pdf(path)
                self.assertEqual(error.exception.status, expected)


class ScanTests(unittest.TestCase):
    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_export_checks_saved_page_labels_and_preserves_existing_files(self):
        pages = [
            {"scan_number": number, "canvas_url": f"canvas{number}", "image_urls": [f"image{number}"]}
            for number in (642, 643, 644)
        ]
        image = pymupdf.Pixmap(pymupdf.csGRAY, (0, 0, 20, 20), False)
        image.clear_with(127)
        data = image.tobytes("png")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            destination = root / "out.pdf"
            with patch.object(bdrc_pages, "download_image", side_effect=[data, ValueError("missing scan")]):
                with self.assertRaisesRegex(ValueError, "Scan 643"):
                    bdrc_pages.export_pdf(destination, pages, "manifest", "part")
            self.assertEqual(list(root.iterdir()), [])
            with patch.object(bdrc_pages, "download_image", return_value=data):
                with patch.object(pymupdf.Document, "set_page_labels", return_value=None):
                    with self.assertRaisesRegex(ValueError, "label does not match scan 642"):
                        bdrc_pages.export_pdf(destination, pages, "manifest", "part")
                self.assertEqual(list(root.iterdir()), [])
                duplicates = []
                bdrc_pages.export_pdf(destination, pages, "manifest", "part", duplicate_images=duplicates)
                self.assertEqual(duplicates, [[642, 643, 644]])
                original = destination.read_bytes()
                with self.assertRaises(FileExistsError):
                    bdrc_pages.export_pdf(destination, pages, "manifest", "part")
                self.assertEqual(destination.read_bytes(), original)
            with pymupdf.open(destination) as document:
                self.assertEqual([page.get_label() for page in document],
                                 ["BDRC img. 642", "BDRC img. 643", "BDRC img. 644"])

    @unittest.skipIf(pymupdf is None, "PyMuPDF unavailable")
    def test_export_with_partial_or_no_ocr(self):
        pages = [
            {"scan_number": number, "canvas_url": f"canvas{number}", "image_urls": [f"image{number}"]}
            for number in (4, 5)
        ]
        image = pymupdf.Pixmap(pymupdf.csGRAY, (0, 0, 20, 20), False)
        image.clear_with(127)
        data = image.tobytes("png")
        add_pdf_page = bdrc_pages.add_pdf_page

        def simulate_recognition(document, pixmap, ocr):
            recognized = document.page_count == 0
            add_pdf_page(document, pixmap, ocr=False)
            if recognized:
                document[-1].insert_text((1, 8), "OCR", fontsize=3)
            return recognized

        with TemporaryDirectory() as folder, patch.object(bdrc_pages, "download_image", return_value=data), \
                patch("tibetan_ocr.require_model"):
            root = Path(folder)
            destination = root / "ocr.pdf"
            with patch.object(bdrc_pages, "add_pdf_page",
                              side_effect=lambda document, pixmap, ocr: add_pdf_page(document, pixmap, False)):
                with self.assertRaisesRegex(ValueError, "no searchable PDF was saved"):
                    bdrc_pages.export_pdf(destination, pages, "manifest", "part", ocr=True)
            self.assertEqual(list(root.iterdir()), [])
            with patch.object(bdrc_pages, "add_pdf_page",
                              side_effect=lambda document, pixmap, ocr: (
                                  add_pdf_page(document, pixmap, False) or True)):
                with self.assertRaisesRegex(ValueError, "lost its Tibetan text layer"):
                    bdrc_pages.export_pdf(destination, pages, "manifest", "part", ocr=True)
            self.assertEqual(list(root.iterdir()), [])
            with patch.object(bdrc_pages, "add_pdf_page", side_effect=simulate_recognition), \
                    patch("tibetan_ocr.has_tibetan_letters", side_effect=lambda text: "OCR" in text):
                self.assertEqual(bdrc_pages.export_pdf(destination, pages, "manifest", "part", ocr=True), [4])
            with pymupdf.open(destination) as document:
                self.assertIn("OCR", document[0].get_text())
                self.assertFalse(document[1].get_text().strip())

    def test_conflicting_labels(self):
        with self.assertRaisesRegex(ValueError, "Conflicting scan labels"):
            bdrc_pages.manifest_pages({
                "sequences": [{"canvases": [{
                    "@id": "https://example.org/canvas",
                    "label": [{"@language": "en", "@value": f"img. {number}"} for number in (1, 2)],
                }]}],
            })

    def test_duplicate_canvas_and_image(self):
        pages = [
            {"scan_number": 1, "canvas_url": "canvas1", "image_urls": ["image1"]},
            {"scan_number": 2, "canvas_url": "canvas2", "image_urls": ["image2"]},
        ]
        bdrc_pages.ensure_unique_pages(pages)
        with self.assertRaisesRegex(ValueError, "Repeated image"):
            bdrc_pages.ensure_unique_pages([pages[0], {**pages[1], "image_urls": ["image1"]}])
        with self.assertRaisesRegex(ValueError, "Repeated canvas"):
            bdrc_pages.ensure_unique_pages([pages[0], {**pages[1], "canvas_url": "canvas1"}])


class PackagingTests(unittest.TestCase):
    def test_packaging_excludes_incidental_files_and_is_reproducible(self):
        project = SCRIPTS.parents[1]
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            shutil.copytree(project / "tools", root / "tools")
            shutil.copytree(project / "pdf-finder", root / "pdf-finder")
            for member in ("LICENSE", "NOTICE"):
                shutil.copyfile(project / member, root / member)
            shutil.copyfile(root / "pdf-finder/SKILL.md", root / "pdf-finder/references/notes.md")
            (root / "pdf-finder/references/sample.sqlite3").write_bytes(b"synthetic")
            (root / "pdf-finder/assets/test.pdf").write_bytes(b"%PDF-synthetic")

            def build(directory):
                subprocess.run(
                    [sys.executable, "-B", str(root / "tools/package.py"), str(directory)],
                    check=True, capture_output=True, timeout=30,
                )

            first, second = root / "first", root / "second"
            build(first)
            for filename in ("pdf-finder/SKILL.md", "pdf-finder/references/dharma.md"):
                doc = root / filename
                doc.write_bytes(doc.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            build(second)
            for name in ("pdf-finder", "dharma-finder"):
                archive = first / f"{name}.zip"
                self.assertEqual(archive.read_bytes(), (second / archive.name).read_bytes())
                with ZipFile(archive) as bundle:
                    names = bundle.namelist()
                    skill = bundle.read(f"{name}/SKILL.md").decode()
                    config = bundle.read(f"{name}/agents/openai.yaml").decode()
                    self.assertIn(f"\nname: {name}\n", skill)
                    self.assertEqual(set(re.findall(r"\$[\w-]+", config)), {"$" + name})
                    for guide in (project / "pdf-finder/references").glob("*.md"):
                        for prefix in ("references/", "references/en/"):
                            self.assertIn(f"{prefix}{guide.name}", skill)
                            self.assertIn(f"{name}/{prefix}{guide.name}", names)
                    for member in names:
                        if not member.endswith(".md"):
                            continue
                        for link in re.findall(r"\]\(([^)]+)\)", bundle.read(member).decode()):
                            if link.startswith(("https://", "http://", "#")):
                                continue
                            path = posixpath.join(posixpath.dirname(member), link.split("#")[0])
                            self.assertIn(posixpath.normpath(path), names, member)
                    self.assertIn(f"{name}/assets/tessdata/LICENSE", names)
                    for member in ("LICENSE", "NOTICE"):
                        self.assertEqual(bundle.read(f"{name}/{member}"), (project / member).read_bytes().replace(b"\r\n", b"\n"))
                    self.assertFalse(any(n.endswith(("notes.md", "sample.sqlite3", "test.pdf")) for n in names))
