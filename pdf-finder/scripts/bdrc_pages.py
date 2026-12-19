"""Resolve BDRC IIIF page links and optionally export verified scans."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import mkstemp
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from pdf_check import open_pdf


IIIF = "https://iiifpres.bdrc.io"
MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
MAX_IMAGE_BYTES = 64 * 1024 * 1024


def read_json(url, local_path):
    if local_path is None:
        request = Request(url, headers={"User-Agent": "dharma-finder/1.0"})
        with urlopen(request, timeout=25) as response:
            data = response.read(MAX_DOCUMENT_BYTES + 1)
    else:
        with local_path.open("rb") as stream:
            data = stream.read(MAX_DOCUMENT_BYTES + 1)
    if len(data) > MAX_DOCUMENT_BYTES:
        raise ValueError("IIIF document exceeds the 16 MiB limit")
    result = json.loads(data)
    if not isinstance(result, dict) or result.get("@id") != url:
        raise ValueError(f"IIIF document does not identify the requested resource: {url}")
    return result


def english_labels(entry):
    label = entry.get("label")
    if isinstance(label, str):
        return [label]
    return [
        value["@value"] for value in label or []
        if value.get("@language") == "en" and isinstance(value.get("@value"), str)
    ]


def resolve_image_group(collection, volume):
    ids = set()
    for entry in collection.get("manifests", []):
        if not any(re.fullmatch(fr"volume\s+{volume}", label.strip(), re.I)
                   for label in english_labels(entry)):
            continue
        url = entry.get("@id", "")
        match = re.fullmatch(fr"{re.escape(IIIF)}/v:bdr:(I[A-Za-z0-9_-]+)/manifest", url)
        if match:
            ids.add(match[1])
    if len(ids) != 1:
        raise ValueError(f"Expected one manifest explicitly labeled volume {volume}; found {len(ids)}")
    return ids.pop()


def manifest_pages(manifest):
    sequences = manifest.get("sequences", [])
    if len(sequences) != 1 or not sequences[0].get("canvases"):
        raise ValueError("Expected one non-empty BDRC IIIF image sequence")
    pages = []
    for canvas in sequences[0]["canvases"]:
        labels = english_labels(canvas)
        numbers = set()
        for label in labels:
            match = re.fullmatch(r"img\.\s*(\d+)", label.strip(), re.I)
            if match:
                numbers.add(int(match[1]))
        if len(numbers) > 1:
            raise ValueError(f"Conflicting scan labels on {canvas['@id']}: {sorted(numbers)}")
        images = []
        for annotation in canvas.get("images", []):
            url = annotation.get("resource", {}).get("@id", "")
            address = urlsplit(url)
            if address.scheme == "https" and address.netloc == "iiif.bdrc.io":
                images.append(url)
        pages.append({
            "scan_number": next(iter(numbers), None),
            "labels": labels,
            "canvas_url": canvas["@id"],
            "image_urls": images,
        })
    return pages


def ensure_unique_pages(pages):
    seen = {"canvas": {}, "image": {}}
    for page in pages:
        scan = page["scan_number"]
        identifiers = {"canvas": [page["canvas_url"]], "image": set(page["image_urls"])}
        for kind, values in identifiers.items():
            for value in values:
                if value in seen[kind]:
                    raise ValueError(f"Repeated {kind} in scans {seen[kind][value]} and {scan}: {value}")
                seen[kind][value] = scan


def bdrc_id(value):
    identifier = value.removeprefix("bdr:")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identifier):
        raise argparse.ArgumentTypeError("pass a BDRC identifier, optionally prefixed by bdr:")
    return identifier


def download_image(url):
    request = Request(url, headers={"User-Agent": "dharma-finder/1.0"})
    with urlopen(request, timeout=25) as response:
        address = urlsplit(response.geturl())
        if address.scheme != "https" or address.netloc != "iiif.bdrc.io":
            raise ValueError("Image response did not come from the BDRC image host")
        if response.headers.get_content_type() not in {"image/png", "image/jpeg", "image/tiff"}:
            raise ValueError("BDRC response was not a supported image")
        data = response.read(MAX_IMAGE_BYTES + 1)
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError("BDRC image is empty or exceeds the per-image size limit")
    return data


def add_pdf_page(document, pixmap, ocr):
    page = document.new_page(width=pixmap.width / 2, height=pixmap.height / 2)
    if ocr:
        from tibetan_ocr import has_tibetan_letters, recognize_pixmap

        with recognize_pixmap(pixmap) as recognized:
            if has_tibetan_letters(recognized[0].get_text()):
                page.show_pdf_page(page.rect, recognized, 0)
                return True
    page.insert_image(page.rect, pixmap=pixmap)
    return False


def export_pdf(destination, pages, manifest_url, part, ocr=False, *, duplicate_images=None):
    if destination.exists():
        raise FileExistsError(f"PDF already exists: {destination}")
    ensure_unique_pages(pages)
    image_urls = []
    for page in pages:
        urls = list(dict.fromkeys(page["image_urls"]))
        if len(urls) != 1:
            raise ValueError(f"Scan {page['scan_number']} has {len(urls)} identifiable image URLs")
        image_urls.append(urls[0])
    try:
        import pymupdf
    except ImportError as error:
        raise ValueError("PDF export requires PyMuPDF; image links work without it") from error
    if ocr:
        from tibetan_ocr import require_model

        require_model()

    # Publish only a complete PDF and keep existing files safe if another run wins the race.
    descriptor, temp_name = mkstemp(prefix=".dharma-", suffix=".pdf", dir=destination.parent)
    os.close(descriptor)
    temp_pdf = Path(temp_name)
    ocr_pages = []
    scans_by_digest = {}
    try:
        with pymupdf.open() as document:
            for page, url in zip(pages, image_urls):
                try:
                    image_data = download_image(url)
                    if duplicate_images is not None:
                        digest = hashlib.sha256(image_data).digest()
                        scans_by_digest.setdefault(digest, []).append(page["scan_number"])
                    pixmap = pymupdf.Pixmap(image_data)
                    if add_pdf_page(document, pixmap, ocr):
                        ocr_pages.append(page["scan_number"])
                except (RuntimeError, ValueError, OSError) as error:
                    raise ValueError(f"Scan {page['scan_number']}: {error}") from error
            if ocr and not ocr_pages:
                raise ValueError("OCR detected no Tibetan letters; no searchable PDF was saved")
            document.set_metadata({
                "title": f"BDRC {part} - scanned pages",
                "subject": manifest_url,
                "keywords": (
                    f"BDRC scan numbers {pages[0]['scan_number']}-{pages[-1]['scan_number']}"
                    + ("; uncorrected Tibetan OCR" if ocr else "")
                ),
            })
            document.set_page_labels([{
                "startpage": 0, "prefix": "BDRC img. ", "style": "D",
                "firstpagenum": pages[0]["scan_number"],
            }])
            document.save(temp_pdf, deflate=True)
        ocr_scans = set(ocr_pages)
        if ocr:
            from tibetan_ocr import has_tibetan_letters
        with open_pdf(temp_pdf) as saved:
            if saved.page_count != len(pages):
                raise ValueError(f"Exported {saved.page_count} pages for {len(pages)} scans")
            for page, original in zip(saved, pages):
                number = original["scan_number"]
                if page.get_label() != f"BDRC img. {number}":
                    raise ValueError(f"Exported page label does not match scan {number}")
                if ocr and number in ocr_scans and not has_tibetan_letters(page.get_text()):
                    raise ValueError(f"Exported scan {number} lost its Tibetan text layer")
        os.link(temp_pdf, destination)
    finally:
        temp_pdf.unlink()
    if duplicate_images is not None:
        duplicate_images.extend(scans for scans in scans_by_digest.values() if len(scans) > 1)
    return ocr_pages


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__ + " 查找 BDRC 书影，可导出已核实的公开扫描页。")
    parser.add_argument("part", type=bdrc_id, help="verified BDRC part instance ID / 已核实的分篇号")
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--image-group", type=bdrc_id, help="verified I-number of the volume / 已核实的卷图组 I 号")
    location.add_argument("--version", type=bdrc_id, help="parent edition instance ID / 所属版本号")
    parser.add_argument("--scan", type=bdrc_id, help="scan instance ID belonging to the edition / 该版本的扫描本编号")
    parser.add_argument("--volume", type=int, help="volume number in the edition / 卷号")
    parser.add_argument("--expect", metavar="FIRST-LAST", help="expected inclusive scan numbers / 预期书影起止图号，含首尾")
    parser.add_argument("--collection-file", type=Path, help="reuse an official collection JSON / 复用官方集合 JSON")
    parser.add_argument("--manifest-file", type=Path, help="reuse an official part manifest JSON / 复用官方分篇清单 JSON")
    parser.add_argument("--pdf", type=Path, help="save verified public scans as a new image PDF / 另存为新的书影 PDF")
    parser.add_argument("--ocr", action="store_true", help="add a local Tibetan search layer to --pdf / 为输出的 PDF 添加本地藏文检索层")
    args = parser.parse_args()
    if args.version and (args.volume is None or args.volume <= 0):
        parser.error("--version requires a positive --volume")
    if args.image_group and (args.volume is not None or args.scan or args.collection_file):
        parser.error("--volume, --scan and --collection-file require --version")
    bounds = None
    if args.expect:
        match = re.fullmatch(r"([1-9]\d*)-([1-9]\d*)", args.expect)
        if not match or int(match[1]) > int(match[2]):
            parser.error("--expect must be an ascending FIRST-LAST range")
        bounds = (int(match[1]), int(match[2]))
    if args.pdf and (bounds is None or args.pdf.suffix.lower() != ".pdf"):
        parser.error("--pdf requires a .pdf destination and a verified --expect FIRST-LAST range")
    if args.ocr and not args.pdf:
        parser.error("--ocr requires --pdf")
    try:
        image_group = args.image_group
        if args.version:
            collection_url = f"{IIIF}/collection/wi:bdr:{args.version}"
            if args.scan:
                collection_url += f"::bdr:{args.scan}"
            collection = read_json(collection_url, args.collection_file)
            image_group = resolve_image_group(collection, args.volume)
        manifest_url = f"{IIIF}/wv:bdr:{args.part}::bdr:{image_group}/manifest"
        pages = manifest_pages(read_json(manifest_url, args.manifest_file))
        if bounds:
            first, last = bounds
            numbers = [page["scan_number"] for page in pages]
            expected = (first + index for index in range(len(numbers)))
            if len(numbers) != last - first + 1 or any(a != b for a, b in zip(numbers, expected)):
                raise ValueError(f"Scan numbers did not match {args.expect}; got {numbers}")
            ensure_unique_pages(pages)
        result = {
            "part": args.part,
            "volume": args.volume,
            "image_group": image_group,
            "manifest_url": manifest_url,
            "pages": pages,
        }
        if args.pdf:
            duplicate_images = []
            ocr_pages = export_pdf(args.pdf, pages, manifest_url, args.part, ocr=args.ocr,
                                   duplicate_images=duplicate_images)
            result["saved_pdf"] = str(args.pdf.resolve())
            if duplicate_images:
                result["identical_image_scan_groups"] = duplicate_images
            if args.ocr:
                result["ocr"] = {
                    "language": "bo",
                    "scan_numbers_with_text": ocr_pages,
                    "scan_numbers_without_text": [
                        page["scan_number"] for page in pages if page["scan_number"] not in ocr_pages
                    ],
                }
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"BDRC lookup failed / BDRC 书影查询失败：{error}")


if __name__ == "__main__":
    main()
