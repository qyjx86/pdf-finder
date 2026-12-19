"""Build and verify both skill archives from the same source tree."""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "pdf-finder"
PROJECT_NOTICES = ("LICENSE", "NOTICE")
RELEASE_FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "assets/THIRD_PARTY.md",
    "assets/THIRD_PARTY.zh-CN.md",
    "assets/ewts/pyewts-1.0.0-py3-none-any.whl",
    "assets/tessdata/LICENSE",
    "assets/tessdata/bod.traineddata",
    "references/bdrc.md",
    "references/dharma.md",
    "references/exa.md",
    "references/general-pdf.md",
    "references/library.md",
    "references/sources.md",
    "references/en/bdrc.md",
    "references/en/dharma.md",
    "references/en/exa.md",
    "references/en/general-pdf.md",
    "references/en/library.md",
    "references/en/sources.md",
    "scripts/bdrc_outline.py",
    "scripts/bdrc_pages.py",
    "scripts/library.py",
    "scripts/pdf_check.py",
    "scripts/tibetan_ocr.py",
)


def package(output, name):
    sources = {relative: PROJECT / relative for relative in PROJECT_NOTICES}
    sources.update({relative: SOURCE / relative for relative in RELEASE_FILES})
    files = {}
    for relative, path in sources.items():
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Expected a regular release file: {path}")
        data = path.read_bytes()
        if path.suffix in (".md", ".yaml", ".py") or path.name in PROJECT_NOTICES:
            data = data.replace(b"\r\n", b"\n")
        if name == "dharma-finder" and relative in ("SKILL.md", "agents/openai.yaml"):
            data = data.replace(b"name: pdf-finder", b"name: dharma-finder")
            data = data.replace(b"$pdf-finder", b"$dharma-finder")
            data = data.replace(b"PDF Finder", b"PDF Finder (Dharma)")
        files[f"{name}/{relative}"] = data

    archive = output / f"{name}.zip"
    with NamedTemporaryFile(prefix=".pdf-finder-", suffix=".zip", dir=output, delete=False) as temp:
        pending = Path(temp.name)
    try:
        with ZipFile(pending, "w", ZIP_DEFLATED) as bundle:
            for member, data in files.items():
                bundle.writestr(ZipInfo(member), data, compress_type=ZIP_DEFLATED)
        with ZipFile(pending) as bundle:
            if bundle.testzip() is not None or bundle.namelist() != list(files):
                raise ValueError(f"Unexpected ZIP contents for {archive}")
            if any(bundle.read(member) != data for member, data in files.items()):
                raise ValueError(f"ZIP content comparison failed for {archive}")
        pending.replace(archive)
    finally:
        pending.unlink(missing_ok=True)
    print(f"Verified {archive} ({len(files)} files)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for skill_name in ("pdf-finder", "dharma-finder"):
        package(args.output, skill_name)
