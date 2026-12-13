"""Shared local Tibetan OCR for scanning and searching Dharma texts."""

from pathlib import Path


TESSDATA = Path(__file__).resolve().parent.parent / "assets" / "tessdata"


def require_model():
    if not (TESSDATA / "bod.traineddata").is_file():
        raise ValueError("Tibetan OCR requires assets/tessdata/bod.traineddata")


def has_tibetan_letters(text):
    return any("\u0f40" <= char <= "\u0f6c" for char in text)


def recognize_pixmap(pixmap):
    import pymupdf

    rgb = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
    if rgb.alpha:
        rgb = pymupdf.Pixmap(rgb, 0)
    rgb.set_dpi(300, 300)
    data = rgb.pdfocr_tobytes(language="bod", tessdata=str(TESSDATA))
    return pymupdf.open(stream=data, filetype="pdf")


def read_scan_page(page):
    import pymupdf

    pixmap = None
    images = page.get_image_info(xrefs=True)
    if page.rotation == 0 and len(images) == 1:
        image = images[0]
        a, b, c, d, _, _ = image["transform"]
        # Use the native pixels for a full-page scan to avoid changing Tibetan letter shapes.
        if (image["xref"] and max(image["width"], image["height"]) <= 3600
                and a > 0 and d > 0 and abs(b) < 0.01 and abs(c) < 0.01
                and pymupdf.Rect(image["bbox"]) == page.rect):
            pixmap = pymupdf.Pixmap(page.parent, image["xref"])
    if pixmap is None:
        scale = min(200 / 72, 3600 / max(page.rect.width, page.rect.height))
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False)
    with recognize_pixmap(pixmap) as recognized:
        text = recognized[0].get_text()
    return text if has_tibetan_letters(text) else ""
