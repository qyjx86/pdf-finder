# Locating a text and its BDRC scans

[简体中文](../bdrc.md)

1. Search Tibetan, Wylie, author and collection together. BUDA distinguishes works, editions, parts and image resources. Confirm the work and edition before locating a volume and part. Keep the credited author and location details.
2. If the web outline fails, look up public metadata at `https://purl.bdrc.io/resource/<record>.ttl`. For a `hasOutline` O-number, try `https://purl.bdrc.io/graph/<O-number>.ttl`. Identify the part by title, colophon or pages. Check `contentLocationStatement` for printed pagination and `contentLocation` for scan, volume and image numbers. Verify both ends of a multi-volume span.
3. Prefer the viewer's IIIF links. Given part and image-group IDs, the scripts below return canvas and image links. Alternatively supply the edition and volume. The script checks the volume label, which may differ from its position in the collection. Specify the scan ID for multiple sets. Compare known image numbers with `--expect`.
4. Inspect the first and last images for title, colophon and marginal numbering. Give the part, printed pages and scan access point. Check licenses, login requirements, gaps and numbering on the platform. A manifest alone does not establish public image access.

For conflicting labels, duplicate canvases or repeated image URLs, inspect adjacent pages in the viewer. Report affected images and resolve uncertain coordinates before exporting.

## Search within an edition

Run examples from the skill folder. On macOS and Linux use `python3` instead of `py -3`. Search by the full cataloged Tibetan title or Wylie. For Wylie-only catalogs the bundled [pyewts library](https://pypi.org/project/pyewts/1.0.0/) converts Tibetan locally while retaining the catalog title. Establish the Tibetan title behind a translated title from a reliable source first.

```powershell
py -3 scripts/bdrc_outline.py MW3PD1288 "nges don phyag rgya chen po'i smon lam"
```

Normalized title matches appear first. Compare part type, author, colophon, position and location for same-title candidates. For one volume with complete coordinates, pass the verified candidate's `bdrc_pages_args` to `bdrc_pages.py` and check the scans. Resolve missing, conflicting or cross-volume coordinates in the official outline, one volume at a time. See the [BDRC linked data API](https://github.com/buda-base/lds-pdi/blob/master/API.md).

## Known part and volume

```powershell
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --version MW3PD1288 --scan W3PD1288 --volume 20 --expect 642-647
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --image-group I4PD38 --expect 642-647
```

These six images correspond to printed pages 627–632 in volume 20 of the 2013 collection for the Third Karmapa's Mahāmudrā aspiration prayer. The printed pages come from the book and record, the image numbers from the part and IIIF manifest. Recheck all values for another text.

If the part manifest is unavailable but the volume's scan range is known, try the official `/v:bdr:<image-group>::si:<first>-<last>/manifest` endpoint. Resolve cross-volume spans, missing pages and conflicts individually without guessing offsets. [BUDA IIIF API](https://github.com/buda-base/buda-iiif-presentation/blob/master/API.md)

## Export on request

Only for permitted public images, a verified range and an explicit request, add `--pdf <path>`. PyMuPDF and an existing destination folder are required.

```powershell
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --image-group I4PD38 --expect 642-647 --pdf ./dayin-yuanwen.pdf
```

The exporter places one scan on each page, reopens the temporary PDF and checks page count and BDRC labels before saving. Metadata preserves the manifest URL. Return image numbers, printed pages, source and file path. Report which image failed on incomplete downloads. For `identical_image_scan_groups`, inspect the indicated images. A repeat may be intentional. Leave coverage open until checked.

For searchable Tibetan add `--ocr`. PyMuPDF runs the bundled Tesseract model locally. Report image numbers with extractable Tibetan letters after reopening and list image-only pages separately. If none were recognized, an image PDF can be exported without OCR if acceptable. Check quotes on the original page. [Tibetan model](https://github.com/tesseract-ocr/tessdata_best/blob/main/bod.traineddata) · [PyMuPDF OCR](https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html)
